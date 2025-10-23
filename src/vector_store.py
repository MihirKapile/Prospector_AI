"""
ease-proto-groq: Vector store utilities

Handles:
- Loading HuggingFace embeddings model
- Creating/loading FAISS vector index from company context
- Used by pipeline to retrieve relevant context for agents
"""

import os
import faiss
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
CONTEXT_FILE_PATH = os.path.join(BASE_DIR, "data", "client_context.txt")
FAISS_INDEX_PATH = os.path.join(BASE_DIR, "data", "faiss_index")

def get_embeddings_model(model_name="all-MiniLM-L6-v2"):
    """
    Initializes the Hugging Face embeddings model for text vectorization.
    """
    print("Loading Hugging Face embeddings model...")
    return HuggingFaceEmbeddings(model_name=model_name)

def create_vector_store(embeddings_model):
    """
    Creates and saves a FAISS vector store from the client context file.
    Splits context into chunks, embeds, and builds index.
    """
    if not os.path.exists(CONTEXT_FILE_PATH):
        print("Error: client_context.txt not found. Please run the document processor first.")
        return None

    with open(CONTEXT_FILE_PATH, "r", encoding="utf-8") as f:
        text_data = f.read()

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    docs = text_splitter.split_text(text_data)
    
    print(f"Creating FAISS index from {len(docs)} text chunks...")
    vector_store = FAISS.from_texts(docs, embeddings_model)
    vector_store.save_local(FAISS_INDEX_PATH)
    print(f"✅ FAISS index saved to {FAISS_INDEX_PATH}")
    return vector_store

def load_vector_store(embeddings_model):
    """
    Loads the FAISS vector store if it exists, otherwise creates it from context.
    """
    if os.path.exists(FAISS_INDEX_PATH):
        print("Loading existing FAISS index...")
        return FAISS.load_local(FAISS_INDEX_PATH, embeddings_model, allow_dangerous_deserialization=True)
    else:
        return create_vector_store(embeddings_model)

if __name__ == '__main__':
    # Example: test query against the vector store
    embeddings = get_embeddings_model()
    db = load_vector_store(embeddings)
    results = db.similarity_search("What is the company's main product?")
    print("\n--- Test Query Results ---")
    for doc in results:
        print(doc.page_content[:200] + "...")