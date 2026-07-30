# ET-Truth-Guard: Unified News Auditor
**Submission for ET AI Hackathon 2026 | Problem Statement 8**

## The Innovation
Business news in 2026 often moves faster than facts can be verified. **ET-Truth-Guard** transforms static text into an "Interactive Intelligence Briefing". By anchoring our auditor to a live-synced **FAISS Vector Vault**, we eliminate AI hallucinations and provide source-cited responses.

## Technical Architecture
- **Retrieval-Augmented Generation (RAG):** Anchors Gemini 2.5 Flash to real-world market data.
- **Semantic Filtering:** Uses FAISS L2 distance thresholds to ensure only relevant facts are used for auditing.
- **Temporal Guardrails:** Dynamic date anchoring prevents the AI from flagging current 2026 events as hallucinations.
- **Hard-Fail Logic:** A compliance guardrail that forces a low credibility score if severe factual contradictions are detected.

## 🚦 Setup Instructions (Required)
1. **Get a Gemini API key** at https://aistudio.google.com/apikey
2. **Set your API key:** copy `.env.example` to `.env` and paste your key:
   ```
   GEMINI_API_KEY=your_key_here
   ```
3. Install dependencies: `uv sync`
4. Sync the Truth Vault: `uv run refresher.py`
5. Launch the Audit Engine: `uv run main.py`
6. Load the `extension/` folder into Chrome (Developer Mode).