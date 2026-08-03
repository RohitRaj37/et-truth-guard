"""Cached FAISS-backed Truth Vault for RAG context retrieval."""

import json
import os

import faiss
import numpy as np

from app import config


class TruthVault:
    """Retrieves ground-truth facts via a FAISS index over vault facts.

    The index is built lazily and cached; it is rebuilt automatically only
    when the vault file's modification time changes.
    """

    def __init__(self, embedder=None, vault_path=None, threshold=None, top_k=None):
        self.embedder = embedder
        self.vault_path = str(vault_path or config.VAULT_PATH)
        self.threshold = config.FAISS_L2_THRESHOLD if threshold is None else threshold
        self.top_k = config.VAULT_TOP_K if top_k is None else top_k
        self._facts: list[str] = []
        self._index: faiss.Index | None = None
        self._mtime: float | None = None

    def _get_embedder(self):
        if self.embedder is None:
            from sentence_transformers import SentenceTransformer

            self.embedder = SentenceTransformer("all-MiniLM-L6-v2")
        return self.embedder

    def _file_mtime(self) -> float | None:
        try:
            return os.path.getmtime(self.vault_path)
        except OSError:
            return None

    def _load(self) -> list[str]:
        try:
            with open(self.vault_path, encoding="utf-8") as f:
                vault_data = json.load(f)
            return [item["fact"] for item in vault_data if item.get("fact")]
        except (OSError, json.JSONDecodeError, KeyError):
            return []

    def _build_index(self, facts: list[str]):
        if not facts:
            self._index = None
            return
        embeddings = self._get_embedder().encode(facts, normalize_embeddings=True)
        index = faiss.IndexFlatIP(embeddings.shape[1])
        index.add(np.asarray(embeddings, dtype="float32"))
        self._index = index

    def _ensure_loaded(self):
        current_mtime = self._file_mtime()
        if self._index is not None and current_mtime == self._mtime:
            return
        self._mtime = current_mtime
        facts = self._load()
        if facts != self._facts:
            self._facts = facts
            self._build_index(facts)

    def search(self, query: str) -> tuple[list[str], list[float]]:
        """Return up to top_k (fact, distance) matches within the threshold.

        Distance is reported as L2 = sqrt(2 - 2*cosine_sim) so the existing
        1.2 threshold keeps its original semantics.
        """
        self._ensure_loaded()
        if self._index is None or not self._facts:
            return [], []

        encoded = self._get_embedder().encode([query[:500]], normalize_embeddings=True)
        cosine_sim, indices = self._index.search(
            np.asarray(encoded, dtype="float32"), min(self.top_k, self._index.ntotal)
        )
        facts, distances = [], []
        for sim, idx in zip(cosine_sim[0], indices[0], strict=True):
            l2 = float(np.sqrt(max(0.0, 2 - 2 * float(sim))))
            if l2 <= self.threshold:
                facts.append(self._facts[idx])
                distances.append(l2)
        return facts, distances

    def retrieve(self, query: str) -> str | None:
        """Return the top matching fact, or None when nothing is relevant."""
        facts, _ = self.search(query)
        return facts[0] if facts else None
