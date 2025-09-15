# distribution/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
import uvicorn, random
from shared.db import engine, SessionLocal, Base
from shared.models import DistributionRecord, Payment
from fastapi.middleware.cors import CORSMiddleware

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Distribution Service")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

class SplitItem(BaseModel):
    label: str
    amount: float
    recipient: str = "placeholder_wallet"

class DistributeIn(BaseModel):
    payment_id: int
    external_id: str
    amount: float
    currency: str
    splits: List[SplitItem]

@app.post("/distribute")
def distribute(payload: DistributeIn):
    db = SessionLocal()
    try:
        # Ensure payment exists
        payment = db.query(Payment).filter(Payment.id == payload.payment_id).first()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment not found")

        records = []
        for s in payload.splits:
            # Simulate a transfer and create a record
            tx_ref = f"SIM_TX_{random.randint(100000,999999)}"
            rec = DistributionRecord(
                payment_id=payload.payment_id,
                recipient=s.recipient,
                amount=s.amount,
                status="succeeded",
                tx_reference=tx_ref
            )
            db.add(rec)
            records.append({"recipient": s.recipient, "amount": s.amount, "tx": tx_ref})
        payment.status = "distributed"
        db.commit()
        return {"status": "ok", "records": records}
    finally:
        db.close()

@app.get("/payment/{payment_id}/distributions")
def get_distributions(payment_id: int):
    db = SessionLocal()
    try:
        recs = db.query(DistributionRecord).filter(DistributionRecord.payment_id == payment_id).all()
        out = [{"recipient": r.recipient, "amount": r.amount, "status": r.status, "tx": r.tx_reference} for r in recs]
        return {"payment_id": payment_id, "distributions": out}
    finally:
        db.close()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8003, reload=True)
