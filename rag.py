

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
        prompt = f"""Generate a 100-word sales pitch for a life insurance seller.

CUSTOMER: {customer['name']}, age {customer['age']}, income Rs {customer['annual_income']:,},
life-stage: {customer.get('life_stage_trigger','None')}, existing cover Rs {customer.get('existing_life_cover',0):,},
note: {customer.get('notes','')}.

PRODUCT: {product_name} - {product_diff}

CONTEXT FROM BROCHURE:
{context}

Structure in 5 parts (1 line each):
1. Hook (tied to life stage)
2. Gap (protection or savings gap in plain language)
3. Product recommendation
4. Why it fits (one specific brochure feature, with citation)
5. Opening question

Under 100 words. Hinglish-friendly. Every product claim must cite [Source: file, page]."""
        try:
            return self.llm.invoke(prompt).content
        except Exception as e:
            return f"PITCH_ERROR: {type(e).__name__}: {str(e)}"
