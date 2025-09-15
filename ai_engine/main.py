# ai_engine/main.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn
from shared.db import engine, SessionLocal, Base
from shared.models import SplitSuggestion, Payment
from fastapi.middleware.cors import CORSMiddleware

# create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Split Engine")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

class PaymentIn(BaseModel):
    payment_id: Optional[int]
    external_id: Optional[str]
    amount: float
    currency: Optional[str] = "INR"
    sender: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    user_rules: Optional[Dict[str, float]] = None  # {"team":50, "tax":20, "savings":30}

@app.post("/suggest")
def suggest(payload: PaymentIn):
    # Simple heuristic "AI"
    amt = payload.amount
    # Priority: if user sent rules, respect them
    if payload.user_rules:
        perc = payload.user_rules
    else:
        # Heuristic by amount thresholds
        if amt >= 100000:
            perc = {"team": 50, "tax": 25, "savings": 25}
        elif amt >= 20000:
            perc = {"team": 60, "tax": 20, "savings": 20}
        elif amt >= 5000:
            perc = {"team": 65, "tax": 15, "savings": 20}
        else:
            perc = {"team": 70, "tax": 10, "savings": 20}

    # compute amounts
    splits = {}
    for k, p in perc.items():
        splits[k] = {"percentage": p, "amount": round((p / 100.0) * amt, 2)}

    # persist suggestion (optional)
    try:
        db = SessionLocal()
        # If payment_id provided, link
        ps = SplitSuggestion(payment_id=payload.payment_id, suggestion=splits)
        db.add(ps)
        db.commit()
    except Exception:
        pass
    finally:
        db.close()

    return {"status": "ok", "suggestion": splits}
    
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)
