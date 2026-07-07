"""
MongoDB se connection yahan set hota hai.
Motor = async MongoDB driver (FastAPI ke sath async use hota hai).
"""
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client = AsyncIOMotorClient(settings.mongo_uri)
db = client[settings.database_name]

# Phase 1: Collections (jaisa design kiya gaya tha)
users_collection = db["users"]
categories_collection = db["categories"]
foods_collection = db["foods"]
cart_collection = db["cart"]
orders_collection = db["orders"]
reviews_collection = db["reviews"]
coupons_collection = db["coupons"]
password_reset_collection = db["password_resets"]   # forgot-password tokens ke liye
token_blacklist_collection = db["token_blacklist"]   # logout ke liye


async def ensure_indexes():
    """App start hote waqt zaroori indexes bana deta hai (performance ke liye)."""
    await users_collection.create_index("email", unique=True)
    await categories_collection.create_index("name")
    await foods_collection.create_index("category_id")
