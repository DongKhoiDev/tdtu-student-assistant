"USE FOR TEST & DEBUGGING ONLY. DO NOT USE IN PRODUCTION."

"""Inspect ChromaDB collections in the workspace vector_store folder.

Usage:
    python scripts/inspect_collections.py
"""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    import chromadb
except Exception as e:
    print("ERROR: cannot import chromadb:", e)
    raise

VECTOR_DIR = Path("data/vector_store")
if not VECTOR_DIR.exists():
    print(f"Vector store dir not found: {VECTOR_DIR}")
    raise SystemExit(1)

client = chromadb.PersistentClient(path=str(VECTOR_DIR))
cols = client.list_collections()
names = [c.name for c in cols]
print("Collections found:", names)
for c in cols:
    try:
        col = client.get_collection(name=c.name)
        print(f"- {c.name}: count={col.count()}")
    except Exception as e:
        print(f"- {c.name}: ERROR reading collection: {e}")
