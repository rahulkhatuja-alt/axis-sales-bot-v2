
import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma

PDF_DIR = "data/products"
PERSIST_DIR = "/content/axis_sales_bot/chroma_products"

def ingest():
    os.makedirs(PDF_DIR, exist_ok=True)
    docs = []
    for fname in os.listdir(PDF_DIR):
        if fname.lower().endswith(".pdf"):
            loader = PyPDFLoader(os.path.join(PDF_DIR, fname))
            pages = loader.load()
            for p in pages:
                p.metadata["source_file"] = fname
                p.metadata["page"] = p.metadata.get("page", 0) + 1
                p.metadata["product_name"] = fname.replace(".pdf","").replace("_"," ").title()
            docs.extend(pages)
    if not docs:
        print("No PDFs found in data/products/. Add Axis Max Life brochures.")
        return
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    Chroma.from_documents(chunks, embeddings, persist_directory=PERSIST_DIR)
    print(f"Ingested {len(chunks)} chunks -> {PERSIST_DIR}")

if __name__ == "__main__":
    ingest()
