# ET-Truth-Guard: Unified News Auditor
**Submission for ET AI Hackathon 2026 | [cite_start]Problem Statement 8** [cite: 1]

## 🛡️ The Innovation
[cite_start]Business news in 2026 often moves faster than facts can be verified[cite: 103]. [cite_start]**ET-Truth-Guard** transforms static text into an "Interactive Intelligence Briefing"[cite: 108]. [cite_start]By anchoring our auditor to a live-synced **FAISS Vector Vault**, we eliminate AI hallucinations and provide source-cited responses[cite: 85].

## 🧠 Technical Architecture
- [cite_start]**Retrieval-Augmented Generation (RAG):** Anchors Gemini 2.5 Flash to real-world market data[cite: 108].
- **Semantic Filtering:** Uses FAISS L2 distance thresholds to ensure only relevant facts are used for auditing.
- **Temporal Guardrails:** Dynamic date anchoring prevents the AI from flagging current 2026 events as hallucinations.
- [cite_start]**Hard-Fail Logic:** A compliance guardrail that forces a low credibility score if severe factual contradictions are detected[cite: 16, 71].

## 🚦 Setup Instructions (Required)
1. Install dependencies: `uv sync`
2. Sync the Truth Vault: `uv run refresher.py`
3. Launch the Audit Engine: `uv run main.py`
4. Load the `extension/` folder into Chrome (Developer Mode).