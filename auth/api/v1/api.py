"""
Main API router that includes all endpoint routers.
"""
from fastapi import APIRouter

from auth.api.v1.endpoints import auth, users

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
