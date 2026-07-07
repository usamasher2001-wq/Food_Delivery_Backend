"""
==================================================
ORDER APIs (Login required - JWT token chahiye)
==================================================
- POST /api/orders              -> cart se order place karna
- GET  /api/orders               -> apne saare orders dekhna
- PUT  /api/orders/{order_id}/cancel -> order cancel karna
"""
from datetime import datetime
import random
from typing import List
from fastapi import APIRouter, HTTPException, Depends
from bson import ObjectId

from app.database import cart_collection, foods_collection, orders_collection, coupons_collection
from app.models import OrderCreate, OrderOut
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("", response_model=OrderOut, status_code=201)
async def place_order(payload: OrderCreate, current_user: dict = Depends(get_current_user)):
    # User ki cart uthao
    cart_items = []
    async for item in cart_collection.find({"user_id": current_user["_id"]}):
        cart_items.append(item)

    if not cart_items:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    order_items = []
    total = 0.0
    for item in cart_items:
        food = await foods_collection.find_one({"_id": ObjectId(item["food_id"])})
        if not food:
            continue
        subtotal = food["price"] * item["quantity"]
        total += subtotal
        order_items.append({
            "food_id": item["food_id"],
            "food_name": food["name"],
            "price": food["price"],
            "quantity": item["quantity"],
        })

    # Optional coupon discount
    if payload.coupon_code:
        coupon = await coupons_collection.find_one({"code": payload.coupon_code, "is_active": True})
        if coupon and coupon["expiry_date"] > datetime.utcnow():
            discount = total * (coupon["discount_percent"] / 100)
            if coupon.get("max_discount"):
                discount = min(discount, coupon["max_discount"])
            total -= discount

    # Delivery confirmation code - customer ye code delivery rider ko order milne par
    # deta hai; admin isay verify kiye baghair order ko "delivered" mark nahi kar sakta
    delivery_code = str(random.randint(1000, 9999))

    order_doc = {
        "user_id": current_user["_id"],
        "items": order_items,
        "total_amount": round(total, 2),
        "status": "pending",
        "delivery_address": payload.delivery_address,
        "phone": payload.phone,
        "notes": payload.notes,
        "payment_method": payload.payment_method,
        "coupon_code": payload.coupon_code,
        "delivery_code": delivery_code,
        "created_at": datetime.utcnow(),
    }
    result = await orders_collection.insert_one(order_doc)

    # Order place hone ke baad cart clear kar do
    await cart_collection.delete_many({"user_id": current_user["_id"]})

    created = await orders_collection.find_one({"_id": result.inserted_id})
    created["id"] = str(created["_id"])
    return created


@router.get("", response_model=List[OrderOut])
async def get_orders(current_user: dict = Depends(get_current_user)):
    orders = []
    async for order in orders_collection.find({"user_id": current_user["_id"]}).sort("created_at", -1):
        order["id"] = str(order["_id"])
        orders.append(order)
    return orders


@router.get("/{order_id}", response_model=OrderOut)
async def get_order_details(order_id: str, current_user: dict = Depends(get_current_user)):
    """Ek single order ki details (Order Tracking screen ke liye)."""
    if not ObjectId.is_valid(order_id):
        raise HTTPException(status_code=400, detail="Invalid order id")

    order = await orders_collection.find_one({"_id": ObjectId(order_id), "user_id": current_user["_id"]})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order["id"] = str(order["_id"])
    return order


@router.put("/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(order_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(order_id):
        raise HTTPException(status_code=400, detail="Invalid order id")

    order = await orders_collection.find_one({"_id": ObjectId(order_id), "user_id": current_user["_id"]})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order["status"] in ("delivered", "cancelled"):
        raise HTTPException(status_code=400, detail=f"Order already {order['status']}, cannot cancel")

    await orders_collection.update_one({"_id": ObjectId(order_id)}, {"$set": {"status": "cancelled"}})
    updated = await orders_collection.find_one({"_id": ObjectId(order_id)})
    updated["id"] = str(updated["_id"])
    return updated
