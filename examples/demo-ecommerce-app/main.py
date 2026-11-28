"""
Demo E-Commerce Microservice Application for CHAOS-INTEL.
Used for validating static ingestion (P1), API tests (P2), chaos injection (P2), and RCA (P3).
"""

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
import time
import random

app = FastAPI(
    title="Demo E-Commerce Service",
    description="Target application for resilience and failure testing.",
    version="1.0.0",
)


class OrderRequest(BaseModel):
    item_id: str
    quantity: int
    customer_id: str


@app.get("/health")
async def health():
    return {"status": "ok", "service": "order-service"}


@app.get("/inventory/{item_id}")
async def get_inventory(item_id: str):
    """Simulates inventory lookup with Redis cache."""
    return {"item_id": item_id, "in_stock": True, "available_quantity": 42}


@app.post("/checkout", status_code=status.HTTP_201_CREATED)
async def checkout(order: OrderRequest):
    """
    Simulates order checkout workflow:
    1. Inventory validation
    2. Payment processing
    3. Order persistence
    """
    # Simulate processing time
    time.sleep(0.05)
    return {
        "order_id": f"ord_{random.randint(1000, 9999)}",
        "status": "CONFIRMED",
        "total_amount": 99.99,
        "item_id": order.item_id,
        "quantity": order.quantity,
    }


@app.post("/payment/process")
async def process_payment(amount: float):
    """Simulates payment gateway."""
    return {"transaction_id": f"txn_{random.randint(10000, 99999)}", "status": "SUCCESS"}
