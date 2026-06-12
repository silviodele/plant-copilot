"""RAG sui manuali macchina: ingestione PDF e ricerca semantica con ChromaDB.

Milestone 4 — implementazione iniziale, da raffinare con chunking più furbo
(per sezione del manuale, così le citazioni hanno riferimenti precisi).
"""
from __future__ import annotations

from pathlib import Path

import chromadb
from pypdf import PdfReader

CHROMA_PATH = ".chroma"
COLLECTION = "manuals"

MANUAL_TOOL = {
    "name": "search_manuals",
    "description": (
        "Cerca nei manuali delle macchine procedure, soglie raccomandate e istruzioni "
        "di manutenzione pertinenti alla query. Restituisce i passaggi più rilevanti "
        "con il documento di provenienza. Usa SEMPRE questo tool prima di raccomandare "
        "un'azione correttiva, così la risposta può citare la procedura ufficiale."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Cosa cercare, es. 'vibrazioni elevate pressa'"},
            "n_results": {"type": "integer", "default": 3},
        },
        "required": ["query"],
    },
}


def _collection() -> chromadb.Collection:
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_or_create_collection(COLLECTION)


def ingest_directory(path: str, chunk_chars: int = 1200) -> int:
    """Indicizza tutti i PDF di una directory. Ritorna il numero di chunk creati."""
    coll = _collection()
    n_chunks = 0
    for pdf_path in Path(path).glob("*.pdf"):
        reader = PdfReader(str(pdf_path))
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            for i in range(0, len(text), chunk_chars):
                chunk = text[i : i + chunk_chars].strip()
                if not chunk:
                    continue
                coll.add(
                    ids=[f"{pdf_path.stem}-p{page_num}-c{i}"],
                    documents=[chunk],
                    metadatas=[{"source": pdf_path.name, "page": page_num}],
                )
                n_chunks += 1
    return n_chunks


def search_manuals(query: str, n_results: int = 3) -> list[dict]:
    coll = _collection()
    res = coll.query(query_texts=[query], n_results=n_results)
    return [
        {"source": meta["source"], "page": meta["page"], "excerpt": doc}
        for doc, meta in zip(res["documents"][0], res["metadatas"][0])
    ]
