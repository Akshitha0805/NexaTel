from rag.store import build_store

if __name__ == "__main__":
    count = build_store()
    print(f"Knowledge base built successfully: {count} chunks indexed.")
