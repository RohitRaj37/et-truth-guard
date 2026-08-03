# ET-Truth-Guard: Unified News Auditor

**Submission for ET AI Hackathon 2026 | Problem Statement 8** | `#GenAI` `#RAG` `#FastAPI` `#ChromeExtension`

![CI](https://github.com/RohitRaj37/et-truth-guard/actions/workflows/ci.yml/badge.svg)

Business news in 2026 moves faster than facts can be verified. **ET-Truth-Guard** turns any news article into an *Interactive Intelligence Briefing*: a 0–100 credibility score with a plain-English verdict, anchored to live market data so the AI can't hallucinate numbers.

## Why it matters (The Innovation)
- Most "fact-checkers" ask an LLM to judge text — which reproduces whatever the model was trained on.
- ET-Truth-Guard instead **anchors the auditor to a live-synced vector vault** of real market prices (Nifty 50, Sensex, USD/INR, gold, crude, etc.) and only lets it make numerical claims when a semantically relevant fact is retrieved.
- Hallucination is attacked on two fronts: a **relevance threshold** (nothing is retrieved → the model must say "unknown") and a **hard-fail shield** (a severe detected contradiction caps the credibility score at 15 no matter what).

## Features
- **RAG ground truth:** FAISS vector search over a `truth_vault.json` curated from yfinance.
- **Semantic relevance gate:** L2 distance threshold — irrelevant facts are never fed to the model.
- **Temporal guardrails:** dynamic date anchoring stops the model flagging current events as "hallucinated".
- **Hard-fail logic:** `fact_risk > 90` or `ai_score > 90` forces credibility ≤ 15 / "Manipulated / Hallucination".
- **Weighted scoring:** `credibility = 100 − (0.6·fact + 0.2·bias + 0.2·AI-signature)`.
- **Structured output:** schema-constrained Gemini JSON with a tolerant fallback parser.
- **Prompt-injection shielding:** untrusted article text is isolated in `<ARTICLE>` tags.
- **Cached FAISS index:** rebuilt only when the vault file changes (not per request).
- **Chrome MV3 extension:** one-click audit of the current tab, with error handling for restricted pages and a dead server.

## Architecture
```
app/
  config.py     # .env loading, paths, tunable thresholds (FAISS_L2_THRESHOLD, VAULT_TOP_K...)
  rag.py        # TruthVault: lazy + cached FAISS index, auto-rebuild on vault change
  auditor.py    # prompt builder, tolerant JSON parser, scoring engine, Gemini client
  main.py       # FastAPI app: POST /analyze, GET /health
refresher.py    # yfinance agent → refreshes truth_vault.json atomically
extension/      # Chrome MV3 extension (popup, styles, manifest)
tests/          # pytest: scoring, parsing, vault caching, API (no network needed)
```

### The pipeline
```
Chrome extension ──> POST /analyze ──> TruthVault (FAISS) ──> relevant fact? ──> Gemini 2.5 Flash
                                        │                                │
                                        │                     (structured JSON verdict)
                                        │                                │
                                        └── no relevant fact ──> "unknown" allowed
                                                                        │
                                        credibility = 100 − risk ── hard-fail shield ──> score + level
```

## Quickstart
Requirements: Python ≥ 3.10, [uv](https://docs.astral.sh/uv/).

1. Get a free Gemini API key at https://aistudio.google.com/apikey
2. `cp .env.example .env` and paste your key:
   ```
   GEMINI_API_KEY=your_key_here
   ```
3. Install and sync the vault (the first `/analyze` call downloads the embedding model):
   ```
   uv sync
   uv run refresher.py
   ```
   No network for yfinance? Use the snapshot: `cp truth_vault.example.json truth_vault.json`.
4. Launch the engine:
   ```
   uv run python -m app.main
   ```
5. Load `extension/` into Chrome via `chrome://extensions` → Developer mode → *Load unpacked*.

### Try the demo
Open `demo_lie.html` in Chrome and click **Run AI Analysis**. It claims *"Nifty 50 plummets to 15,000"* on a fabricated emergency — the vault knows the real index level, so the hard-fail shield should drag the score down to "Manipulated / Hallucination".

## API
- `GET /health` → `{"status": "ok", "model": "...", "api_key_set": bool}`
- `POST /analyze`
  ```json
  { "text": "<article>", "url": "https://...", "title": "..." }
  ```
  →
  ```json
  { "score": 0-100, "level": "Verified Safe|Suspicious|High Risk|Manipulated / Hallucination",
    "explanation": "...", "ground_truth_used": true }
  ```
  HTTP 503 when `GEMINI_API_KEY` is missing; 422 for invalid payloads; 502 if the model returns unparseable output.

## Tests & lint
```
uv run ruff check .
uv run pytest -q
```
CI runs both on every push/PR (`.github/workflows/ci.yml`).

## Tuning knobs (`.env`)
| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_MODEL` | `gemini-2.5-flash` | Audit model |
| `MAX_ARTICLE_CHARS` | `2500` | Chars of article sent to the model |
| `FAISS_L2_THRESHOLD` | `1.2` | Max L2 distance for a fact to be considered relevant |
| `VAULT_TOP_K` | `1` | Facts retrieved per audit |

## License
MIT
