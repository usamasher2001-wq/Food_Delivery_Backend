"""
==================================================
FOOD APIs
==================================================
- GET /api/categories          -> saari categories
- GET /api/foods                -> food list (category filter ke sath bhi)
- GET /api/foods/{food_id}      -> ek food ki details
"""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from bson import ObjectId

from app.database import categories_collection, foods_collection
from app.models import CategoryOut, FoodOut

router = APIRouter(prefix="/api", tags=["Food"])


@router.get("/categories", response_model=List[CategoryOut])
async def get_categories():
    categories = []
    async for cat in categories_collection.find():
        cat["id"] = str(cat["_id"])
        categories.append(cat)
    return categories


@router.get("/foods", response_model=List[FoodOut])
async def get_food_list(
    category_id: Optional[str] = Query(None, description="Filter by category id"),
    search: Optional[str] = Query(None, description="Search by food name"),
):
    query = {}
    if category_id:
        query["category_id"] = category_id
    if search:
        query["name"] = {"$regex": search, "$options": "i"}

    foods = []
    async for food in foods_collection.find(query):
        food["id"] = str(food["_id"])
        foods.append(food)
    return foods


@router.get("/foods/{food_id}", response_model=FoodOut)
async def get_food_details(food_id: str):
    if not ObjectId.is_valid(food_id):
        raise HTTPException(status_code=400, detail="Invalid food id")

    food = await foods_collection.find_one({"_id": ObjectId(food_id)})
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    food["id"] = str(food["_id"])
    return food
