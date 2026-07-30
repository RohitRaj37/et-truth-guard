import os
import json
import yfinance as yf
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VAULT_PATH = os.path.join(BASE_DIR, "truth_vault.json")

def update_vault():
    print("Syncing Live 2026 Market Intelligence...")

    tickers = {
        "Nifty 50": "^NSEI",
        "HDFC Bank": "HDFCBANK.NS",
        "Reliance Industries": "RELIANCE.NS",
        "Gold (24K)": "GLD",
        "USD to INR": "INR=X"
    }

    new_facts = []
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    for name, symbol in tickers.items():
        try:
            data = yf.Ticker(symbol).history(period="1d")
            price = round(data['Close'].iloc[-1], 2)

            if any(x in name for x in ["INR", "Nifty", "Reliance", "HDFC"]):
                fact_text = f"As of {current_time}, the {name} is trading at Rs.{price}."
            else:
                fact_text = f"As of {current_time}, {name} is trading at ${price} (USD)."

            new_facts.append({"fact": fact_text})
            print(f"Synced: {name} -> {price}")
        except Exception as e:
            print(f"Failed to sync {name}: {e}")

    with open(VAULT_PATH, "w", encoding="utf-8") as f:
        json.dump(new_facts, f, indent=2)

    print(f"\nTruth Vault updated at {VAULT_PATH}")

if __name__ == "__main__":
    update_vault()
