"""Sync live market prices into the Truth Vault used as RAG ground truth."""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

import yfinance as yf

BASE_DIR = Path(__file__).resolve().parent
VAULT_PATH = BASE_DIR / "truth_vault.json"

TICKERS = [
    {"name": "Nifty 50", "symbol": "^NSEI", "unit": "Rs.", "format": "the {name} index is trading at {unit}{price}"},
    {"name": "Sensex", "symbol": "^BSESN", "unit": "Rs.", "format": "the {name} index is trading at {unit}{price}"},
    {"name": "HDFC Bank", "symbol": "HDFCBANK.NS", "unit": "Rs.", "format": "the {name} stock is trading at {unit}{price}"},
    {"name": "Reliance Industries", "symbol": "RELIANCE.NS", "unit": "Rs.", "format": "the {name} stock is trading at {unit}{price}"},
    {"name": "TCS", "symbol": "TCS.NS", "unit": "Rs.", "format": "the {name} stock is trading at {unit}{price}"},
    {"name": "Infosys", "symbol": "INFY.NS", "unit": "Rs.", "format": "the {name} stock is trading at {unit}{price}"},
    {"name": "USD to INR", "symbol": "INR=X", "unit": "Rs.", "format": "1 USD equals {unit}{price} INR"},
    {"name": "Gold", "symbol": "GLD", "unit": "$", "format": "the {name} ETF (GLD) is trading at {unit}{price}"},
    {"name": "Crude Oil (WTI)", "symbol": "CL=F", "unit": "$", "format": "the {name} futures contract is trading at {unit}{price}"},
]


def fetch_price(ticker: dict, current_time: str) -> dict:
    data = yf.Ticker(ticker["symbol"]).history(period="1d")
    price = round(float(data["Close"].iloc[-1]), 2)
    fact = ticker["format"].format(name=ticker["name"], unit=ticker["unit"], price=price)
    return {
        "fact": f"As of {current_time}, {fact}.",
        "ticker": ticker["symbol"],
        "name": ticker["name"],
        "updated_at": current_time,
    }


def update_vault() -> int:
    print("Syncing live market intelligence...")
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    facts = []
    failures = 0

    for ticker in TICKERS:
        try:
            facts.append(fetch_price(ticker, current_time))
            print(f"Synced: {ticker['name']} ({ticker['symbol']})")
        except Exception as exc:
            failures += 1
            print(f"Failed to sync {ticker['name']} ({ticker['symbol']}): {exc}")

    if not facts:
        print(f"FATAL: no facts could be fetched ({failures} failed). Vault left unchanged.")
        return 1

    VAULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=VAULT_PATH.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(facts, f, indent=2)
        os.replace(tmp_path, VAULT_PATH)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    print(f"\nTruth Vault updated at {VAULT_PATH} ({len(facts)} facts, {failures} failures)")
    return 0


if __name__ == "__main__":
    raise SystemExit(update_vault())
