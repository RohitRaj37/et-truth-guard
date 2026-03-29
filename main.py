import json
import numpy as np
import faiss
import datetime
from fastapi import FastAPI
from pydantic import BaseModel
from google import genai
from sentence_transformers import SentenceTransformer
from fastapi.middleware.cors import CORSMiddleware

# --- 1. App Initialization ---
app = FastAPI(title="ET Unified Risk Scoring Engine")

# Enable CORS for Chrome Extension communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

GEMINI_API_KEY = "GEMINI_API_KEY"
client = genai.Client(api_key=GEMINI_API_KEY)

# 'all-MiniLM-L6-v2' is the standard for high-speed semantic search
embedder = SentenceTransformer('all-MiniLM-L6-v2')

class ArticleData(BaseModel):
    text: str

# RAG Engine: The Truth Vault with Relevance Threshold ---
def get_vault_context(query_text):
    try:
        with open("truth_vault.json", "r") as f:
            vault_data = json.load(f)
        
        facts = [item['fact'] for item in vault_data]
        
        # Build FAISS Index
        fact_embeddings = embedder.encode(facts)
        index = faiss.IndexFlatL2(fact_embeddings.shape[1])
        index.add(np.array(fact_embeddings))
        
        # Search for closest match and capture the DISTANCE
        query_vec = embedder.encode([query_text[:500]])
        distances, indices = index.search(np.array(query_vec), 1)
        # 1.2 is a solid threshold for this specific model.
        if distances[0][0] > 1.2:
            return "No specific financial ground-truth available for this general topic."
        
        return facts[indices[0][0]]
    except Exception as e:
        print(f"Vault Error: {e}")
        return "Truth Vault currently offline."

#  Main Analysis Logic ---
@app.post("/analyze")
async def analyze_article(data: ArticleData):
    # Anchor the AI to the actual present to prevent "2026 Hallucination" errors
    current_date = datetime.date.today().strftime("%B %d, %Y")
    
    # RAG Step: Retrieve context (now with relevance check)
    ground_truth = get_vault_context(data.text)
    
    prompt = f"""
    Act as a Senior Financial and News Auditor. 
    
    SYSTEM CONTEXT:
    - TODAY'S DATE: {current_date}
    - RETRIEVED GROUND TRUTH: {ground_truth}
    
    NEWS CONTENT TO AUDIT: 
    {data.text[:2500]}

    AUDIT INSTRUCTIONS:
    1. TEMPORAL AUDIT: If the news mentions dates around {current_date} or events like 'IPL 2026', 
       mark them as VALID. Do NOT flag current/future dates near today as hallucinations.
    2. NUMERICAL AUDIT: Only if the news mentions a number found in the 'RETRIEVED GROUND TRUTH', 
       check for contradictions. If they differ, set fact_risk = 100. Otherwise, set it to 0.
    3. BIAS AUDIT: Rate (0-100) for "Pump and Dump" signals, extreme fear-mongering, or urgency.
    4. AI SIGNATURE: Rate (0-100) for structural hallucinations (non-existent entities or impossible events).

    Return ONLY this JSON format:
    {{
        "fact_risk": int,
        "bias_score": int,
        "ai_score": int,
        "explanation": "Briefly state the verdict based on the audit."
    }}
    """
    
    try:
        # Use Gemini 2.5 Flash for speed and high rate limits
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=prompt
        )
        
        raw_text = response.text.replace("```json", "").replace("```", "").strip()
        data_out = json.loads(raw_text)

        # --- THE SCORING ENGINE ---
        # Formula: 100 - (60% Fact + 20% Bias + 20% AI)
        risk_calc = (0.6 * data_out['fact_risk']) + (0.2 * data_out['bias_score']) + (0.2 * data_out['ai_score'])
        credibility = round(100 - risk_calc)
        
        level = "Verified Safe" if credibility > 75 else "Suspicious"

        # --- HARD-FAIL SHIELD ---
        # If the AI or Fact audit detects a severe lie (>90%), force the score down.
        if data_out['ai_score'] > 90 or data_out['fact_risk'] > 90:
            credibility = min(credibility, 15)
            level = "Manipulated / Hallucination"
        elif credibility < 40:
            level = "High Risk"

        return {
            "score": credibility,
            "level": level,
            "explanation": f"Audit Context: Today is {current_date}. {data_out['explanation']}"
        }

    except Exception as e:
        print(f"Backend Error: {e}")
        return {"score": 0, "level": "System Error", "explanation": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)