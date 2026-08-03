from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app

client = TestClient(app)


class FakeAuditor:
    model = "gemini-2.5-flash"

    def __init__(self, result=None, error=None):
        self.result = result or {
            "score": 92,
            "level": "Verified Safe",
            "explanation": "Audit Context: Today is X. looks fine",
        }
        self.error = error

    def audit(self, text, vault):
        if self.error:
            raise self.error
        return self.result


class TestHealth:
    def test_health_ok(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestAnalyze:
    def test_valid_article_returns_score(self, monkeypatch):
        monkeypatch.setattr(main_module, "auditor", FakeAuditor())
        response = client.post("/analyze", json={"text": "A sufficiently long news article body here."})
        assert response.status_code == 200
        body = response.json()
        assert body["score"] == 92
        assert body["level"] == "Verified Safe"

    def test_empty_text_rejected(self, monkeypatch):
        monkeypatch.setattr(main_module, "auditor", FakeAuditor())
        response = client.post("/analyze", json={"text": "short"})
        assert response.status_code == 422

    def test_missing_key_returns_503(self, monkeypatch):
        monkeypatch.setattr(main_module, "auditor", FakeAuditor(error=RuntimeError("GEMINI_API_KEY is not set")))
        response = client.post("/analyze", json={"text": "A sufficiently long news article body here."})
        assert response.status_code == 503

    def test_invalid_model_output_returns_502(self, monkeypatch):
        monkeypatch.setattr(
            main_module, "auditor", FakeAuditor(error=ValueError("no JSON object found in model response"))
        )
        response = client.post("/analyze", json={"text": "A sufficiently long news article body here."})
        assert response.status_code == 502

    def test_unexpected_error_returns_500(self, monkeypatch):
        monkeypatch.setattr(main_module, "auditor", FakeAuditor(error=Exception("boom")))
        response = client.post("/analyze", json={"text": "A sufficiently long news article body here."})
        assert response.status_code == 500
