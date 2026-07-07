"""
Pehla ADMIN user banane ke liye ye script chalao:
    python create_admin.py

Ye terminal mein aap se naam, email, password poochega aur
role="admin" ke sath ek user database mein bana dega.
"""
import asyncio
from datetime import datetime
from app.database import users_collection
from app.utils.security import hash_password


async def create_admin():
    print("=== Naya Admin User Banayein ===")
    name = input("Admin ka naam: ").strip()
    email = input("Admin ka email: ").strip()
    password = input("Admin ka password: ").strip()

    existing = await users_collection.find_one({"email": email})
    if existing:
        # Agar user pehle se hai, use bas admin bana do
        await users_collection.update_one({"email": email}, {"$set": {"role": "admin"}})
        print(f"\n'{email}' pehle se registered tha, ab use ADMIN bana diya gaya hai.")
        return

    admin_doc = {
        "name": name,
        "email": email,
        "phone": None,
        "address": None,
        "role": "admin",
        "hashed_password": hash_password(password),
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    await users_collection.insert_one(admin_doc)
    print(f"\nAdmin user '{email}' successfully ban gaya hai! Ab is se admin panel login kar sakte hain.")


if __name__ == "__main__":
    asyncio.run(create_admin())
