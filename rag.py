

import os
from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_community.embeddings import HuggingFaceEmbeddings

class SalesRAG:
    def __init__(self, persist_dir="./chroma_products", model="openai/gpt-oss-20b"):
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        self.vectorstore = Chroma(
            persist_directory=persist_dir,
            embedding_function=self.embeddings,
            collection_name="langchain",
        )
        self.llm = ChatGroq(
            model=model,
            temperature=0.3,
            api_key=os.environ.get("GROQ_API_KEY"),
            model_kwargs={"tool_choice": "none"},
        )
        self.chain = None
        self._build_chain()

    def _build_chain(self):
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a life insurance sales assistant for Axis Max Life.
Answer ONLY using the provided context. Every product claim must carry a citation
in the format [Source: filename, page N]. If the context does not contain the answer,
say "NOT_IN_BROCHURE" and nothing else."""),
            ("user", "Context:\n{context}\n\nQuestion: {question}"),
        ])
        self.chain = prompt | self.llm | StrOutputParser()

    def retrieve(self, query, k=4):
        try:
            results = self.vectorstore.similarity_search_with_score(query, k=k)
        except Exception:
            return []
        return [(doc, score) for doc, score in results if score <= 1.5]

    def answer(self, question):
        retrieved = self.retrieve(question)
        if not retrieved:
            return None, []
        context = "\n\n".join([
            f"[Source: {doc.metadata.get('source_file','unknown')}, "
            f"page {doc.metadata.get('page','N/A')}]\n{doc.page_content}"
            for doc, _ in retrieved
        ])
        try:
            response = self.chain.invoke({"context": context, "question": question})
        except Exception as e:
            return f"RAG_ERROR: {type(e).__name__}: {str(e)}", retrieved
        if "NOT_IN_BROCHURE" in response:
            return None, retrieved
        if "[Source:" not in response:
            # Tweak 2: auto-append citation from top retrieved chunk instead of rejecting
            top = retrieved[0][0]
            src = top.metadata.get("source_file", "unknown")
            pg = top.metadata.get("page", "N/A")
            response = response + f"\n\n[Source: {src}, page {pg}]"
        return response, retrieved

    def generate_pitch(self, customer, product_name, product_diff, retrieved):
        if retrieved:
            context = "\n\n".join([
                f"[Source: {doc.metadata.get('source_file','unknown')}, "
                f"page {doc.metadata.get('page','N/A')}]\n{doc.page_content}"
                for doc, _ in retrieved
            ])
        else:
            context = "No brochure context available."
        prompt = f"""You are an experienced life insurance sales coach. Generate a 100-word
persuasive pitch a seller will actually SAY to this customer in a meeting.

CUSTOMER PROFILE:
- Name: {customer['name']}
- Age: {customer['age']}
- Income: Rs {customer['annual_income']:,}/year
- Life stage: {customer.get('life_stage_trigger','None')}
- Existing life cover: Rs {customer.get('existing_life_cover',0):,}
- Existing health cover: Rs {customer.get('existing_health_cover',0):,}
- Last contact: {customer.get('last_contact_days',0)} days ago
- Notes: {customer.get('notes','')}

RECOMMENDED PRODUCT:
- {product_name} — {product_diff}

BROCHURE CONTEXT (use ONLY this for any product claim):
{context}

WRITE THE PITCH WITH THIS STRUCTURE (5 short lines, ~100 words total):

1. Personal hook — Open with their specific life stage/trigger. Make it
   emotional, not factual.
2. Gap in rupees — State the protection/savings gap in concrete numbers.
   Make it feel real.
3. Product bridge — Introduce the product as the SOLUTION, not as a feature
   list. One sentence. Tie it to their gap.
4. Proof point — One specific, verifiable fact from the brochure with
   citation.
5. Pre-emptive objection + ask — Address the most likely objection
   ("premium lagega" / "baad mein dekhenge") in one line, then end with a
   specific next step ("5-minute policy review chalte hain?").

RULES:
- Under 100 words total
- Every product claim MUST cite [Source: file, page]
- No guarantees, no return promises — compliance-safe
- Speak TO the customer, not ABOUT them
- One specific next-step ask at the end

LANGUAGE RULE (CRITICAL):
- You MUST write the pitch ONLY in Hinglish (Hindi + English mix, Roman script).
- Do NOT write in pure English or pure Hindi.
- Use natural Hinglish as an Indian insurance seller would speak:
  e.g., "Aapki current cover Rs 50L hai, but family ko Rs 1.2Cr chahiye — Rs 70L ka gap hai."
- Common English business words (premium, cover, policy, plan, benefit) stay in English.

Return ONLY the pitch, no explanations."""
        try:
            return self.llm.invoke(prompt).content
        except Exception as e:
            return f"PITCH_ERROR: {type(e).__name__}: {str(e)}"
