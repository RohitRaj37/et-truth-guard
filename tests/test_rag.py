import json
import os

from app.rag import TruthVault
from tests.fake_embedder import BowEmbedder

FACTS = [
    "As of 2026-03-29 18:46, the Nifty 50 index is trading at Rs.22819.6.",
    "As of 2026-03-29 18:46, the HDFC Bank stock is trading at Rs.756.2.",
    "As of 2026-03-29 18:46, 1 USD equals Rs.94.31 INR.",
]


def _write_vault(path, facts):
    with open(path, "w", encoding="utf-8") as f:
        json.dump([{"fact": fact} for fact in facts], f)


class TestTruthVault:
    def test_retrieves_relevant_fact(self, tmp_path):
        vault_file = tmp_path / "truth_vault.json"
        _write_vault(vault_file, FACTS)
        embedder = BowEmbedder(FACTS)
        vault = TruthVault(embedder=embedder, vault_path=vault_file, top_k=1)

        fact = vault.retrieve("Nifty 50 has crashed to 15000 today")
        assert fact is not None
        assert "Nifty 50" in fact

    def test_returns_none_for_unrelated_query(self, tmp_path):
        vault_file = tmp_path / "truth_vault.json"
        _write_vault(vault_file, FACTS)
        embedder = BowEmbedder(FACTS)
        vault = TruthVault(embedder=embedder, vault_path=vault_file, top_k=1)

        assert vault.retrieve("cricket match results from yesterday") is None

    def test_rebuilds_index_when_vault_changes(self, tmp_path):
        vault_file = tmp_path / "truth_vault.json"
        _write_vault(vault_file, FACTS)
        embedder = BowEmbedder(FACTS)
        vault = TruthVault(embedder=embedder, vault_path=vault_file, top_k=1)

        encode_calls = []

        def counting_encode(texts, normalize_embeddings=True):
            if isinstance(texts, list) and len(texts) > 1:
                encode_calls.append(1)
            return BowEmbedder.encode(embedder, texts, normalize_embeddings=normalize_embeddings)

        vault.embedder.encode = counting_encode

        vault.search("Nifty 50")
        first_calls = len(encode_calls)
        vault.search("Nifty 50")
        assert len(encode_calls) == first_calls

        new_facts = FACTS + [
            "As of 2026-03-29 18:46, the TCS stock is trading at Rs.3900.1."
        ]
        _write_vault(vault_file, new_facts)
        future = os.path.getmtime(vault_file) + 10
        os.utime(vault_file, (future, future))

        vault.search("TCS stock price today")
        assert len(encode_calls) > first_calls

    def test_missing_vault_returns_none(self, tmp_path):
        embedder = BowEmbedder([])
        vault = TruthVault(embedder=embedder, vault_path=tmp_path / "missing.json")
        assert vault.retrieve("anything") is None
