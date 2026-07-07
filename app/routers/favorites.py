"""
==================================================
FAVORITES APIs (Login required - JWT token chahiye)
==================================================
- GET    /api/favorites           -> customer ki favorite foods (poori details ke sath)
- POST   /api/favorites/{food_id} -> favorite mein add karna
- DELETE /api/favorites/{food_id} -> favorite se hataana
"""
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.database import users_collection, foods_collection
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/favorites", tags=["Favorites"])


@router.get("")
async def get_favorites(current_user: dict = Depends(get_current_user)):
    favorite_ids = current_user.get("favorite_food_ids", []) or []
    if not favorite_ids:
        return []

    valid_ids = [ObjectId(fid) for fid in favorite_ids if ObjectId.is_valid(fid)]
    if not valid_ids:
        return []

    foods = []
    async for food in foods_collection.find({"_id": {"$in": valid_ids}}):
        food["id"] = str(food["_id"])
        del food["_id"]   # raw ObjectId hata do, warna JSON serialize fail ho jata hai
        foods.append(food)
    return foods


@router.post("/{food_id}")
async def add_favorite(food_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(food_id):
        raise HTTPException(status_code=400, detail="Invalid food id")

    food = await foods_collection.find_one({"_id": ObjectId(food_id)})
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    # $addToSet duplicate add hone se bachata hai
    await users_collection.update_one(
        {"_id": ObjectId(current_user["_id"])},
        {"$addToSet": {"favorite_food_ids": food_id}},
    )
    return {"message": "Added to favorites"}


@router.delete("/{food_id}")
async def remove_favorite(food_id: str, current_user: dict = Depends(get_current_user)):
    await users_collection.update_one(
        {"_id": ObjectId(current_user["_id"])},
        {"$pull": {"favorite_food_ids": food_id}},
    )
    return {"message": "Removed from favorites"}
