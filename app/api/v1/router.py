"""
Aggregates all v1 endpoint routers into one. Future modules (Virtual
Numbers, Voice, WhatsApp, Wallet, Billing, etc.) each get their own
endpoints/<module>.py file and one line here — nothing else changes.
"""
from fastapi import APIRouter

from app.api.v1.endpoints import health, sms

api_router = APIRouter()
api_router.include_router(sms.router)
api_router.include_router(health.router)
