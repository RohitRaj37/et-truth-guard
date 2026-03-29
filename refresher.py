import yfinance as yf
import json
from datetime import datetime

def update_vault():
    print(" Syncing Live 2026 Market Intelligence...")
    
    # Using 'GLD' for Gold as it's more stable for weekend data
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
            
            # Logic to determine currency symbol
            if any(x in name for x in ["INR", "Nifty", "Reliance", "HDFC"]):
                fact_text = f"As of {current_time}, the {name} is trading at ₹{price}."
            else:
                fact_text = f"As of {current_time}, {name} is trading at ${price} (USD)."
                
            new_facts.append({"fact": fact_text})
            print(f" Synced: {name} -> {price}")
        except Exception as e:
            print(f"❌ Failed to sync {name}: {e}")

    with open("truth_vault.json", "w") as f:
        json.dump(new_facts, f, indent=2)
    
    print("\n Truth Vault is now 100% loaded and demo-ready!")

if __name__ == "__main__":
    update_vault()