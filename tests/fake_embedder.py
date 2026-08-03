import re

import numpy as np


class BowEmbedder:
    """Deterministic bag-of-words embedder for tests (no model download)."""

    def __init__(self, docs):
        self.vocab = {}
        for doc in docs:
            for word in self._tokens(doc):
                self.vocab.setdefault(word, len(self.vocab))

    @staticmethod
    def _tokens(text):
        return re.findall(r"[a-z0-9]+", str(text).lower())

    def encode(self, texts, normalize_embeddings=True):
        if isinstance(texts, str):
            texts = [texts]
        out = np.zeros((len(texts), len(self.vocab)))
        for i, text in enumerate(texts):
            for word in self._tokens(text):
                if word in self.vocab:
                    out[i, self.vocab[word]] += 1
        if normalize_embeddings:
            norms = np.linalg.norm(out, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            out = out / norms
        return out
