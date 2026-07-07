"""
==================================================
CART APIs (Login required - JWT token chahiye)
==================================================
- POST   /api/cart/add            -> cart mein item add karna
- DELETE /api/cart/{cart_item_id} -> cart se item hataana
- PUT    /api/cart/{cart_item_id} -> quantity update karna
- GET    /api/cart                -> apni cart dekhna
"""
from datetime import datetime
from typing import List
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.database import cart_collection, foods_collection
from app.models import CartItemCreate, CartItemUpdate, CartItemOut
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/cart", tags=["Cart"])


@router.get("", response_model=List[CartItemOut])
async def get_cart(current_user: dict = Depends(get_current_user)):
    items = []
    async for item in cart_collection.find({"user_id": current_user["_id"]}):
        item["id"] = str(item["_id"])
        items.append(item)
    return items


@router.post("/add", response_model=CartItemOut, status_code=201)
async def add_to_cart(payload: CartItemCreate, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(payload.food_id):
        raise HTTPException(status_code=400, detail="Invalid food id")

    food = await foods_collection.find_one({"_id": ObjectId(payload.food_id)})
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    # Agar item pehle se cart mein hai, quantity increment kar do
    existing = await cart_collection.find_one({
        "user_id": current_user["_id"], "food_id": payload.food_id
    })
    if existing:
        new_qty = existing["quantity"] + payload.quantity
        await cart_collection.update_one({"_id": existing["_id"]}, {"$set": {"quantity": new_qty}})
        updated = await cart_collection.find_one({"_id": existing["_id"]})
        updated["id"] = str(updated["_id"])
        return updated

    doc = {
        "user_id": current_user["_id"],
        "food_id": payload.food_id,
        "quantity": payload.quantity,
        "added_at": datetime.utcnow(),
    }
    result = await cart_collection.insert_one(doc)
    created = await cart_collection.find_one({"_id": result.inserted_id})
    created["id"] = str(created["_id"])
    return created


@router.put("/{cart_item_id}", response_model=CartItemOut)
async def update_cart_quantity(
    cart_item_id: str, payload: CartItemUpdate, current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(cart_item_id):
        raise HTTPException(status_code=400, detail="Invalid cart item id")

    item = await cart_collection.find_one({"_id": ObjectId(cart_item_id), "user_id": current_user["_id"]})
    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    if payload.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be greater than 0")

    await cart_collection.update_one({"_id": ObjectId(cart_item_id)}, {"$set": {"quantity": payload.quantity}})
    updated = await cart_collection.find_one({"_id": ObjectId(cart_item_id)})
    updated["id"] = str(updated["_id"])
    return updated


@router.delete("/{cart_item_id}")
async def remove_from_cart(cart_item_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(cart_item_id):
        raise HTTPException(status_code=400, detail="Invalid cart item id")

    result = await cart_collection.delete_one({"_id": ObjectId(cart_item_id), "user_id": current_user["_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")

    return {"message": "Item removed from cart"}
