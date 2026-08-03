"""FastAPI entry point for the ET Truth Guard audit engine."""

import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app import config
from app.auditor import GeminiAuditor
from app.rag import TruthVault

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="ET Unified Risk Scoring Engine", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

vault = TruthVault()
auditor = GeminiAuditor()


class ArticleData(BaseModel):
    text: str = Field(min_length=10, max_length=100_000, description="News article text to audit")
    url: str = Field(default="", description="Source URL of the article, if known")
    title: str = Field(default="", description="Source title of the article, if known")


@app.get("/health")
def health():
    return {"status": "ok", "model": auditor.model, "api_key_set": bool(config.GEMINI_API_KEY)}


@app.post("/analyze")
async def analyze_article(data: ArticleData):
    try:
        return auditor.audit(data.text, vault)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=f"Model returned invalid output: {exc}") from exc
    except Exception as exc:
        logging.getLogger(__name__).exception("audit failed")
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
