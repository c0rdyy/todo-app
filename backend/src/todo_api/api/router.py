"""Сборка всех роутеров API в один."""

from fastapi import APIRouter

from todo_api.api.v1 import auth, health, tasks

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router, prefix="/v1")
api_router.include_router(tasks.router, prefix="/v1")
