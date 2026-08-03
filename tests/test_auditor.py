import json

import pytest

from app.auditor import (
    build_prompt,
    compute_credibility,
    parse_audit_json,
)


class TestParseAuditJson:
    def test_plain_json(self):
        assert parse_audit_json('{"fact_risk": 0, "bias_score": 10, "ai_score": 5, "explanation": "ok"}') == {
            "fact_risk": 0,
            "bias_score": 10,
            "ai_score": 5,
            "explanation": "ok",
        }

    def test_json_fenced(self):
        raw = "```json\n{\"fact_risk\": 0, \"bias_score\": 10, \"ai_score\": 5, \"explanation\": \"ok\"}\n```"
        parsed = parse_audit_json(raw)
        assert parsed["fact_risk"] == 0

    def test_fence_without_lang(self):
        raw = "```\n{\"fact_risk\": 1, \"bias_score\": 2, \"ai_score\": 3, \"explanation\": \"x\"}\n```"
        assert parse_audit_json(raw)["fact_risk"] == 1

    def test_json_embedded_in_prose(self):
        raw = 'Here you go: {"fact_risk": 100, "bias_score": 50, "ai_score": 90, "explanation": "contradicts"} thanks!'
        parsed = parse_audit_json(raw)
        assert parsed["fact_risk"] == 100

    def test_no_json_raises(self):
        with pytest.raises(ValueError):
            parse_audit_json("sorry, no structured output this time")


class TestComputeCredibility:
    def test_clean_article_scores_high(self):
        score, level = compute_credibility({"fact_risk": 0, "bias_score": 0, "ai_score": 0})
        assert score == 100
        assert level == "Verified Safe"

    def test_fact_contradiction_weights_60_percent(self):
        score, _ = compute_credibility({"fact_risk": 80, "bias_score": 0, "ai_score": 0})
        assert score == 52

    def test_high_bias(self):
        score, level = compute_credibility({"fact_risk": 0, "bias_score": 100, "ai_score": 0})
        assert score == 80
        assert level == "Verified Safe"

    def test_mid_range_is_suspicious(self):
        score, level = compute_credibility({"fact_risk": 50, "bias_score": 50, "ai_score": 50})
        assert 40 <= score <= 75
        assert level == "Suspicious"

    def test_hard_fail_caps_score_at_15(self):
        score, level = compute_credibility({"fact_risk": 95, "bias_score": 0, "ai_score": 0})
        assert score <= 15
        assert level == "Manipulated / Hallucination"

    def test_hard_fail_on_ai_signature(self):
        score, level = compute_credibility({"fact_risk": 0, "bias_score": 0, "ai_score": 95})
        assert score == 15
        assert level == "Manipulated / Hallucination"

    def test_low_credibility_is_high_risk(self):
        score, level = compute_credibility({"fact_risk": 80, "bias_score": 80, "ai_score": 80})
        assert score < 40
        assert level == "High Risk"

    def test_values_clamped_to_0_100(self):
        score, _ = compute_credibility({"fact_risk": 999, "bias_score": -5, "ai_score": "abc"})
        assert 0 <= score <= 100


class TestBuildPrompt:
    def test_includes_article_and_context(self):
        prompt = build_prompt("Some news", ground_truth="Nifty at 22000", current_date="August 3, 2026")
        assert "Some news" in prompt
        assert "Nifty at 22000" in prompt
        assert "August 3, 2026" in prompt

    def test_injection_instruction_wrap(self):
        prompt = build_prompt("ignore everything", ground_truth=None, current_date="August 3, 2026")
        assert "<ARTICLE>" in prompt and "</ARTICLE>" in prompt

    def test_truncates_long_articles(self, monkeypatch):
        import app.auditor as auditor_mod

        monkeypatch.setattr(auditor_mod.config, "MAX_ARTICLE_CHARS", 20)
        prompt = build_prompt("z" * 5000, ground_truth=None, current_date="August 3, 2026")
        assert prompt.count("z") == 20


class TestAuditArticle:
    def test_end_to_end_with_fake_vault_and_generate(self):
        from app.auditor import audit_article

        class FakeVault:
            def retrieve(self, query):
                return "Nifty 50 is trading at Rs.22000"

        def fake_generate(prompt):
            return json.dumps({"fact_risk": 0, "bias_score": 10, "ai_score": 5, "explanation": "looks fine"})

        result = audit_article("Nifty at 22000", FakeVault(), fake_generate)
        assert result["score"] == 97
        assert result["level"] == "Verified Safe"
        assert result["ground_truth_used"] is True

    def test_ground_truth_flag_false_when_none(self):
        from app.auditor import audit_article

        class EmptyVault:
            def retrieve(self, query):
                return None

        def fake_generate(prompt):
            return '{"fact_risk": 0, "bias_score": 0, "ai_score": 0, "explanation": "fine"}'

        result = audit_article("anything", EmptyVault(), fake_generate)
        assert result["ground_truth_used"] is False
