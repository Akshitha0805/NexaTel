import json
from pathlib import Path
import numpy as np
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
KB_DIR = ROOT / "knowledge_base"
STORE = ROOT / "data" / "vector_store.json"

EMBED_MODEL = "gemini-embedding-2"

class VectorStore:
    def __init__(self):
        self.client = genai.Client()
        self.records = []
        if STORE.exists():
            self.records = json.loads(STORE.read_text(encoding="utf-8"))

    def embed(self, text):
        result = self.client.models.embed_content(
            model=EMBED_MODEL,
            contents=text,
            config=types.EmbedContentConfig(
                output_dimensionality=768
            )
        )
        return result.embeddings[0].values

    def search(self, query, top_k=4):
        if not self.records:
            return []

        q = np.array(self.embed(
            f"task: search result | query: {query}"
        ), dtype=np.float32)

        results = []
        for record in self.records:
            v = np.array(record["embedding"], dtype=np.float32)
            denom = np.linalg.norm(q) * np.linalg.norm(v)
            score = float(np.dot(q, v) / denom) if denom else 0.0
            results.append((score, record))

        results.sort(key=lambda x: x[0], reverse=True)

        return [
            {
                "score": score,
                "source": record["source"],
                "text": record["text"]
            }
            for score, record in results[:top_k]
        ]

    def save(self):
        STORE.write_text(
            json.dumps(self.records),
            encoding="utf-8"
        )

def build_store(chunk_size=1200):
    client = genai.Client()
    records = []

    for path in sorted(KB_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8").strip()

        # Simple paragraph-aware chunks.
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        current = ""

        for paragraph in paragraphs:
            if len(current) + len(paragraph) + 2 <= chunk_size:
                current = f"{current}\n\n{paragraph}".strip()
            else:
                if current:
                    records.append((path.name, current))
                current = paragraph

        if current:
            records.append((path.name, current))

    store = VectorStore()
    store.records = []

    for source, text in records:
        result = client.models.embed_content(
            model=EMBED_MODEL,
            contents=f"title: {source} | text: {text}",
            config=types.EmbedContentConfig(
                output_dimensionality=768
            )
        )
        vector = result.embeddings[0].values

        store.records.append({
            "source": source,
            "text": text,
            "embedding": vector
        })

    store.save()
    return len(store.records)
