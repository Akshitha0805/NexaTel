from rag.store import VectorStore

_store = None

def search_knowledge_base(query, top_k=4):
    global _store
    if _store is None:
        _store = VectorStore()

    results = _store.search(query, top_k=int(top_k))
    return {
        "query": query,
        "results": results
    }
