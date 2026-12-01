"""Retrieval: given a question, find the evidence items that answer it.

embed.py    the only module that calls Voyage (embeddings and reranking)
keyword.py  BM25 keyword search
index.py    an in-memory index that runs keyword, vector, hybrid or hybrid + rerank search
"""
