"""RAG for the PubMed Research Agent: exact abstract sentence retrieval.

The app imports `from rag import index_abstracts, retrieve_sentences`; the code
lives in rag/retrieval/. See README.md for the section folders.
"""

from .retrieval import index_abstracts, retrieve_sentences, split_abstract_sentences

__all__ = ["index_abstracts", "retrieve_sentences", "split_abstract_sentences"]
