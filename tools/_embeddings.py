"""
tools/_embeddings.py
---------------------
Shared embedding helper for all MABA tools that query ChromaDB.

Uses google-genai SDK directly (CustomGeminiEmbeddings) so that
the gemini-embedding-2-preview model works correctly — the older
langchain-google-genai wrapper returns an IndexError with this model
when batching multiple documents.
"""

from __future__ import annotations

import os
from typing import List


class CustomGeminiEmbeddings:
    """
    LangChain-compatible embeddings class backed by google-genai SDK.

    Implements embed_documents() and embed_query() so it can be passed
    directly to langchain_chroma.Chroma(embedding_function=...).
    """

    def __init__(self, model_name: str = "gemini-embedding-2-preview") -> None:
        from google import genai  # imported lazily to avoid top-level cost
        self._client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_name = model_name

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings: List[List[float]] = []
        for text in texts:
            response = self._client.models.embed_content(
                model=self.model_name,
                contents=text,
            )
            embeddings.append(response.embeddings[0].values)
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


def get_embeddings(model_name: str = "gemini-embedding-2-preview") -> CustomGeminiEmbeddings:
    """Return a ready-to-use CustomGeminiEmbeddings instance."""
    return CustomGeminiEmbeddings(model_name=model_name)
