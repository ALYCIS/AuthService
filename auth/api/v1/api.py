"""
Main API router that includes all endpoint routers.
"""
from fastapi import APIRouter

from auth.api.v1.endpoints import auth, users, google_auth, gmail, token_service, whatsapp, whatsapp_auth

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(google_auth.router, prefix="/auth/google", tags=["google-auth"])
api_router.include_router(gmail.router, prefix="/gmail", tags=["gmail"])
api_router.include_router(whatsapp.router, prefix="/whatsapp", tags=["whatsapp"])
api_router.include_router(whatsapp_auth.router, prefix="/auth/whatsapp", tags=["whatsapp-auth"])
api_router.include_router(token_service.router, prefix="/token-service", tags=["token-service"])
