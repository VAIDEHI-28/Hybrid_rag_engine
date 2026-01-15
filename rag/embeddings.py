import os

def embed(texts):
    # Gemini embeddings disabled on free tier
    # Return None to safely disable RAG
    print("⚠️ Embeddings disabled (Gemini free tier).")
    return None
