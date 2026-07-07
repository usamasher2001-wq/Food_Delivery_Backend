"""
==================================================
ADMIN APIs (Admin login required - role must be 'admin')
==================================================
- POST   /api/admin/categories              -> naya category add karna
- DELETE /api/admin/categories/{id}         -> category delete karna
- POST   /api/admin/foods                   -> naya food add karna
- PUT    /api/admin/foods/{id}               -> food edit karna
- DELETE /api/admin/foods/{id}               -> food delete karna
- POST   /api/admin/foods/{id}/image         -> food ki image upload karna
- GET    /api/admin/orders                   -> saare orders dekhna
- PUT    /api/admin/orders/{id}/status       -> order ka status change karna
- GET    /api/admin/customers                -> saare customers dekhna
- GET    /api/admin/reports/sales            -> sales report (total revenue, order counts)
- GET    /api/admin/dashboard                -> dashboard summary stats
"""
import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from bson import ObjectId

from app.database import (
    categories_collection, foods_collection, orders_collection,
    users_collection, cart_collection,
)
from app.models import CategoryCreate, CategoryOut, FoodCreate, FoodOut, OrderOut, UserOut
from app.utils.deps import get_current_admin
from pydantic import BaseModel

router = APIRouter(prefix="/api/admin", tags=["Admin"])

UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

VALID_STATUSES = ["pending", "confirmed", "preparing", "out_for_delivery", "delivered", "cancelled"]


class OrderStatusUpdate(BaseModel):
    status: str


class DeliveryCodeVerify(BaseModel):
    code: str


class FoodUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category_id: Optional[str] = None
    is_available: Optional[bool] = None


# ==================================================
# CATEGORIES
# ==================================================
@router.post("/categories", response_model=CategoryOut, status_code=201)
async def add_category(payload: CategoryCreate, admin: dict = Depends(get_current_admin)):
    doc = payload.model_dump()
    result = await categories_collection.insert_one(doc)
    created = await categories_collection.find_one({"_id": result.inserted_id})
    created["id"] = str(created["_id"])
    return created


@router.delete("/categories/{category_id}")
async def delete_category(category_id: str, admin: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(category_id):
        raise HTTPException(status_code=400, detail="Invalid category id")

    result = await categories_collection.delete_one({"_id": ObjectId(category_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"message": "Category deleted"}


# ==================================================
# FOODS
# ==================================================
@router.post("/foods", response_model=FoodOut, status_code=201)
async def add_food(payload: FoodCreate, admin: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(payload.category_id):
        raise HTTPException(status_code=400, detail="Invalid category id")

    category = await categories_collection.find_one({"_id": ObjectId(payload.category_id)})
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    doc = payload.model_dump()
    result = await foods_collection.insert_one(doc)
    created = await foods_collection.find_one({"_id": result.inserted_id})
    created["id"] = str(created["_id"])
    return created


@router.put("/foods/{food_id}", response_model=FoodOut)
async def edit_food(food_id: str, payload: FoodUpdate, admin: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(food_id):
        raise HTTPException(status_code=400, detail="Invalid food id")

    food = await foods_collection.find_one({"_id": ObjectId(food_id)})
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if update_data:
        await foods_collection.update_one({"_id": ObjectId(food_id)}, {"$set": update_data})

    updated = await foods_collection.find_one({"_id": ObjectId(food_id)})
    updated["id"] = str(updated["_id"])
    return updated


@router.delete("/foods/{food_id}")
async def delete_food(food_id: str, admin: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(food_id):
        raise HTTPException(status_code=400, detail="Invalid food id")

    result = await foods_collection.delete_one({"_id": ObjectId(food_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Food not found")
    return {"message": "Food deleted"}


@router.post("/foods/{food_id}/image")
async def upload_food_image(
    food_id: str, file: UploadFile = File(...), admin: dict = Depends(get_current_admin)
):
    if not ObjectId.is_valid(food_id):
        raise HTTPException(status_code=400, detail="Invalid food id")

    food = await foods_collection.find_one({"_id": ObjectId(food_id)})
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")

    allowed_ext = {".jpg", ".jpeg", ".png", ".webp"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail="Only jpg, jpeg, png, webp images are allowed")

    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    contents = await file.read()
    with open(filepath, "wb") as f:
        f.write(contents)

    image_url = f"/static/uploads/{filename}"
    await foods_collection.update_one({"_id": ObjectId(food_id)}, {"$set": {"image_url": image_url}})

    return {"message": "Image uploaded successfully", "image_url": image_url}


# ==================================================
# ORDERS
# ==================================================
async def _attach_customer_info(order: dict) -> dict:
    """Order document mein customer ka naam/email join kar deta hai
    (Order khud sirf user_id store karta hai, naam nahi)."""
    order["id"] = str(order["_id"])
    del order["_id"]   # raw MongoDB ObjectId hata do, warna JSON serialize fail ho jata hai

    customer = None
    if ObjectId.is_valid(order.get("user_id", "")):
        customer = await users_collection.find_one({"_id": ObjectId(order["user_id"])})
    order["customer_name"] = customer["name"] if customer else "Unknown"
    order["customer_email"] = customer["email"] if customer else None
    order["customer_phone"] = order.get("phone") or (customer.get("phone") if customer else None)
    return order


@router.get("/orders")
async def view_all_orders(
    status_filter: Optional[str] = None, admin: dict = Depends(get_current_admin)
):
    query = {}
    if status_filter:
        query["status"] = status_filter

    orders = []
    async for order in orders_collection.find(query).sort("created_at", -1):
        orders.append(await _attach_customer_info(order))
    return orders


@router.put("/orders/{order_id}/status")
async def change_order_status(
    order_id: str, payload: OrderStatusUpdate, admin: dict = Depends(get_current_admin)
):
    if not ObjectId.is_valid(order_id):
        raise HTTPException(status_code=400, detail="Invalid order id")

    if payload.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Status must be one of: {VALID_STATUSES}")

    if payload.status == "delivered":
        raise HTTPException(
            status_code=400,
            detail="'Delivered' status ke liye customer ka delivery code verify karna zaroori hai. "
                   "Is dropdown se nahi, 'Verify & Deliver' button se karein.",
        )

    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    await orders_collection.update_one({"_id": ObjectId(order_id)}, {"$set": {"status": payload.status}})
    updated = await orders_collection.find_one({"_id": ObjectId(order_id)})
    return await _attach_customer_info(updated)


@router.put("/orders/{order_id}/verify-delivery")
async def verify_delivery(
    order_id: str, payload: DeliveryCodeVerify, admin: dict = Depends(get_current_admin)
):
    """Customer se mila hua delivery code check karta hai, sahi hone par order ko 'delivered' mark karta hai."""
    if not ObjectId.is_valid(order_id):
        raise HTTPException(status_code=400, detail="Invalid order id")

    order = await orders_collection.find_one({"_id": ObjectId(order_id)})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.get("status") == "delivered":
        raise HTTPException(status_code=400, detail="Order is already marked as delivered")
    if order.get("status") == "cancelled":
        raise HTTPException(status_code=400, detail="Cancelled order cannot be delivered")

    if str(order.get("delivery_code", "")).strip() != str(payload.code).strip():
        raise HTTPException(status_code=400, detail="Incorrect delivery code. Customer se dobara confirm karein.")

    await orders_collection.update_one({"_id": ObjectId(order_id)}, {"$set": {"status": "delivered"}})
    updated = await orders_collection.find_one({"_id": ObjectId(order_id)})
    return await _attach_customer_info(updated)


# ==================================================
# CUSTOMERS
# ==================================================
@router.get("/customers", response_model=List[UserOut])
async def view_customers(admin: dict = Depends(get_current_admin)):
    customers = []
    async for user in users_collection.find({"role": "customer"}):
        user["id"] = str(user["_id"])
        customers.append(user)
    return customers


# ==================================================
# SALES REPORTS
# ==================================================
@router.get("/reports/sales")
async def sales_report(admin: dict = Depends(get_current_admin)):
    pipeline = [
        {"$match": {"status": {"$ne": "cancelled"}}},
        {"$group": {
            "_id": None,
            "total_revenue": {"$sum": "$total_amount"},
            "total_orders": {"$sum": 1},
        }},
    ]
    result = await orders_collection.aggregate(pipeline).to_list(length=1)
    summary = result[0] if result else {"total_revenue": 0, "total_orders": 0}

    status_pipeline = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    status_counts = {}
    async for row in orders_collection.aggregate(status_pipeline):
        status_counts[row["_id"]] = row["count"]

    # Top 5 best-selling foods
    top_foods_pipeline = [
        {"$match": {"status": {"$ne": "cancelled"}}},
        {"$unwind": "$items"},
        {"$group": {
            "_id": "$items.food_name",
            "total_quantity_sold": {"$sum": "$items.quantity"},
            "total_revenue": {"$sum": {"$multiply": ["$items.price", "$items.quantity"]}},
        }},
        {"$sort": {"total_quantity_sold": -1}},
        {"$limit": 5},
    ]
    top_foods = []
    async for row in orders_collection.aggregate(top_foods_pipeline):
        top_foods.append({
            "food_name": row["_id"],
            "quantity_sold": row["total_quantity_sold"],
            "revenue": row["total_revenue"],
        })

    return {
        "total_revenue": round(summary.get("total_revenue", 0), 2),
        "total_orders": summary.get("total_orders", 0),
        "orders_by_status": status_counts,
        "top_selling_foods": top_foods,
    }


# ==================================================
# DASHBOARD SUMMARY
# ==================================================
@router.get("/dashboard")
async def dashboard_summary(admin: dict = Depends(get_current_admin)):
    total_foods = await foods_collection.count_documents({})
    total_categories = await categories_collection.count_documents({})
    total_customers = await users_collection.count_documents({"role": "customer"})
    total_orders = await orders_collection.count_documents({})
    pending_orders = await orders_collection.count_documents({"status": "pending"})

    revenue_pipeline = [
        {"$match": {"status": {"$ne": "cancelled"}}},
        {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}},
    ]
    revenue_result = await orders_collection.aggregate(revenue_pipeline).to_list(length=1)
    total_revenue = revenue_result[0]["total"] if revenue_result else 0

    recent_orders = []
    async for order in orders_collection.find().sort("created_at", -1).limit(5):
        recent_orders.append(await _attach_customer_info(order))

    return {
        "total_foods": total_foods,
        "total_categories": total_categories,
        "total_customers": total_customers,
        "total_orders": total_orders,
        "pending_orders": pending_orders,
        "total_revenue": round(total_revenue, 2),
        "recent_orders": recent_orders,
    }
