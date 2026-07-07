"""
Food Delivery App - Backend Entry Point
Run karne ka tareeqa README.md mein likha hai.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import auth, food, cart, order, admin, favorites
from app.database import ensure_indexes

app = FastAPI(
    title="Food Delivery App API",
    description="Phase 1 (DB Design) + Phase 2 (Backend APIs) + Phase 3 (Admin Panel APIs)",
    version="1.0.0",
)

# Uploaded food images yahan se serve hongi, e.g. http://127.0.0.1:8000/static/uploads/xyz.jpg
os.makedirs("static/uploads", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.on_event("startup")
async def on_startup():
    await ensure_indexes()

# CORS - taa ke frontend (React/Flutter/etc) is API ko call kar sake
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(food.router)
app.include_router(cart.router)
app.include_router(order.router)
app.include_router(admin.router)
app.include_router(favorites.router)


@app.get("/")
async def root():
    return {"message": "Food Delivery API is running. Visit /docs for Swagger UI."}
