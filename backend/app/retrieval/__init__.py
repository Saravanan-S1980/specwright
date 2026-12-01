"""Retrieval: given a question, find the evidence items that answer it.

chunks.py       what text we index for each item (plain, Q+A for transcripts, or contextual)
contextualize.py  model-written "where does this chunk sit in its document" lines, with prompt caching
embed.py        the only module that calls Voyage (embeddings and reranking)
keyword.py      BM25 keyword search
index.py        an in-memory index that runs keyword, vector, hybrid or hybrid + rerank search
"""
