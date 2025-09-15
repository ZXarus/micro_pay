# payment_ingestion/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import uvicorn, httpx
from shared.db import engine, SessionLocal, Base
from shared.models import Payment, SplitSuggestion, DistributionRecord
from fastapi.middleware.cors import CORSMiddleware

Base.metadata.create_all(bind=engine)

AI_ENGINE_URL = "http://localhost:8002/suggest"
DISTRIBUTION_URL = "http://localhost:8003/distribute"

app = FastAPI(title="Payment Ingestion")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

class PaymentIn(BaseModel):
    external_id: str
    amount: float
    currency: Optional[str] = "INR"
    sender: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}
    user_rules: Optional[Dict[str, float]] = None  # {"team":50, ...}

@app.post("/receive_payment")
def receive_payment(payload: PaymentIn):
    db = SessionLocal()
    try:
        # persist
        p = Payment(
            external_id=payload.external_id,
            amount=payload.amount,
            currency=payload.currency,
            sender=payload.sender,
            metadata=payload.metadata,
            status="received"
        )
        db.add(p); db.commit(); db.refresh(p)

        # 1) ask AI engine for suggestion
        ai_payload = {
            "payment_id": p.id,
            "external_id": p.external_id,
            "amount": p.amount,
            "currency": p.currency,
            "sender": p.sender,
            "metadata": p.metadata,
            "user_rules": payload.user_rules
        }
        with httpx.Client(timeout=10.0) as client:
            ai_resp = client.post(AI_ENGINE_URL, json=ai_payload)
            ai_resp.raise_for_status()
            ai_data = ai_resp.json()

        suggestion = ai_data.get("suggestion", {})
        # store suggestion
        ss = SplitSuggestion(payment_id=p.id, suggestion=suggestion)
        db.add(ss); db.commit()

        # prepare splits payload for distribution
        splits = []
        for label, obj in suggestion.items():
            splits.append({
                "label": label,
                # recipient placeholder - in real app this is actual wallet/account
                "recipient": f"{label}_wallet",
                "amount": obj["amount"]
            })

        dist_payload = {
            "payment_id": p.id,
            "external_id": p.external_id,
            "amount": p.amount,
            "currency": p.currency,
            "splits": splits
        }
        with httpx.Client(timeout=15.0) as client:
            dist_resp = client.post(DISTRIBUTION_URL, json=dist_payload)
            dist_resp.raise_for_status()
            dist_data = dist_resp.json()

        # mark distributed
        p.status = "distributed"
        db.commit()

        return {
            "status": "ok",
            "payment_id": p.id,
            "suggestion": suggestion,
            "distribution": dist_data.get("records", [])
        }
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=f"Upstream error: {e}")
    finally:
        db.close()

@app.get("/payments")
def list_payments():
    db = SessionLocal()
    try:
        payments = db.query(Payment).order_by(Payment.created_at.desc()).all()
        out = []
        for p in payments:
            out.append({
                "id": p.id,
                "external_id": p.external_id,
                "amount": p.amount,
                "currency": p.currency,
                "sender": p.sender,
                "status": p.status,
                "created_at": p.created_at.isoformat()
            })
        return {"payments": out}
    finally:
        db.close()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
