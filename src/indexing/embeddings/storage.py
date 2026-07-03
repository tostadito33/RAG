from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb

CONFIG_FILE = "embedding_index_config.json"
STATS_FILE = "embedding_index_stats.json"


def get_collection(persist_dir: Path, collection_name: str):
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    return client.get_or_create_collection(name=collection_name, metadata={"hnsw:space": "cosine"})


def reset_collection(persist_dir: Path, collection_name: str):
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass
    return client.get_or_create_collection(name=collection_name, metadata={"hnsw:space": "cosine"})


def write_index_files(persist_dir: Path, config_payload: dict[str, Any], stats: dict[str, Any]) -> None:
    persist_dir.mkdir(parents=True, exist_ok=True)
    (persist_dir / CONFIG_FILE).write_text(json.dumps(config_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (persist_dir / STATS_FILE).write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


def read_stats(persist_dir: Path) -> dict[str, Any]:
    path = persist_dir / STATS_FILE
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8-sig"))
