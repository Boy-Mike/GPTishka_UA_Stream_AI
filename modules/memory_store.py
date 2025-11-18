# memory_store.py
import os
import sqlite3
import time
from typing import List

import chromadb
from chromadb.config import Settings

DATA_DIR = os.path.join(os.path.dirname(__file__), "memory")
SQLITE_PATH = os.path.join(DATA_DIR, "brain.db")
CHROMA_DIR = os.path.join(DATA_DIR, "chroma")

os.makedirs(DATA_DIR, exist_ok=True)

# --- SQLite для метаданих ---
_conn = sqlite3.connect(SQLITE_PATH)
_cur = _conn.cursor()
_cur.execute(
    """CREATE TABLE IF NOT EXISTS memories (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts INTEGER,
  user TEXT,
  text TEXT
)"""
)
_cur.execute(
    """CREATE TABLE IF NOT EXISTS summaries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  day TEXT,
  text TEXT
)"""
)
_conn.commit()

# --- Chroma для векторного пошуку ---
_client = chromadb.PersistentClient(
    path=CHROMA_DIR, settings=Settings(allow_reset=False)
)
_collection = _client.get_or_create_collection("gptishka_mem")


def add_memory(user: str, text: str, embed_fn) -> None:
    ts = int(time.time())
    _cur.execute("INSERT INTO memories(ts,user,text) VALUES(?,?,?)", (ts, user, text))
    _conn.commit()
    try:
        emb = embed_fn(text)
        _collection.add(
            ids=[f"m:{ts}"],
            embeddings=[emb],
            metadatas=[{"user": user, "ts": ts}],
            documents=[text],
        )
    except Exception as e:
        print("[mem-embed-add]", e)


def search_memories(query: str, embed_fn, top_k: int = 4) -> List[str]:
    try:
        emb = embed_fn(query)
        res = _collection.query(query_embeddings=[emb], n_results=top_k)
        return res.get("documents", [[]])[0]
    except Exception as e:
        print("[mem-search]", e)
        return []


def write_daily_summary(day: str, text: str):
    _cur.execute("INSERT INTO summaries(day,text) VALUES(?,?)", (day, text))
    _conn.commit()


def latest_summary(day: str) -> str:
    row = _cur.execute(
        "SELECT text FROM summaries WHERE day=? ORDER BY id DESC LIMIT 1", (day,)
    ).fetchone()
    return row[0] if row else ""
