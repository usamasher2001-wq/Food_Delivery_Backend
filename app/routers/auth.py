"""
==================================================
AUTHENTICATION APIs
==================================================
- POST /api/auth/register        -> naya user banana
- POST /api/auth/login            -> login karke JWT token lena
- POST /api/auth/logout           -> token ko blacklist karna
- POST /api/auth/forgot-password  -> reset token generate karna
- POST /api/auth/reset-password   -> naya password set karna
"""
import secrets
import os
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, status, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from bson import ObjectId

from app.database import users_collection, password_reset_collection, token_blacklist_collection
from app.models import (
    UserCreate, UserOut, Token, ForgotPasswordRequest, ResetPasswordRequest,
    ProfileUpdate, ChangePasswordRequest,
)
from app.utils.security import hash_password, verify_password, create_access_token
from app.utils.deps import get_current_user, oauth2_scheme

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.get("/me", response_model=UserOut)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Login hone wale user ki apni details (role samet) return karta hai."""
    current_user["id"] = current_user["_id"]
    return current_user


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate):
    existing = await users_collection.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_doc = user.model_dump(exclude={"password"})
    user_doc["hashed_password"] = hash_password(user.password)
    user_doc["is_active"] = True
    user_doc["created_at"] = datetime.utcnow()

    result = await users_collection.insert_one(user_doc)
    created = await users_collection.find_one({"_id": result.inserted_id})
    created["id"] = str(created["_id"])
    return created


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # form_data.username field mein hum email bhejenge
    user = await users_collection.find_one({"email": form_data.username})
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    access_token = create_access_token(data={"sub": str(user["_id"])})
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
async def logout(token: str = Depends(oauth2_scheme), current_user: dict = Depends(get_current_user)):
    # Token ko blacklist collection mein daal dete hain taa ke dobara use na ho sake
    await token_blacklist_collection.insert_one({"token": token, "blacklisted_at": datetime.utcnow()})
    return {"message": "Logged out successfully"}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    user = await users_collection.find_one({"email": payload.email})
    if not user:
        # Security ke liye hamesha same message dete hain (user enumeration se bachne ke liye)
        return {"message": "If this email exists, a reset link has been generated"}

    reset_token = secrets.token_urlsafe(32)
    await password_reset_collection.insert_one({
        "email": payload.email,
        "token": reset_token,
        "expires_at": datetime.utcnow() + timedelta(minutes=30),
        "used": False,
    })

    # NOTE: Real project mein ye token email ke zariye bhejte hain (SMTP/SendGrid).
    # Testing ke liye hum ye token seedha response mein wapas kar rahe hain.
    return {
        "message": "Reset token generated (in production this would be emailed)",
        "reset_token": reset_token,
    }


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest):
    record = await password_reset_collection.find_one({"token": payload.token, "used": False})
    if not record:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token")
    if record["expires_at"] < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Reset token has expired")

    new_hashed = hash_password(payload.new_password)
    await users_collection.update_one(
        {"email": record["email"]}, {"$set": {"hashed_password": new_hashed}}
    )
    await password_reset_collection.update_one({"token": payload.token}, {"$set": {"used": True}})

    return {"message": "Password has been reset successfully"}


@router.put("/profile", response_model=UserOut)
async def update_profile(payload: ProfileUpdate, current_user: dict = Depends(get_current_user)):
    """Customer apna naam/phone/address edit kar sakta hai."""
    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if update_data:
        await users_collection.update_one(
            {"_id": ObjectId(current_user["_id"])}, {"$set": update_data}
        )
    updated = await users_collection.find_one({"_id": ObjectId(current_user["_id"])})
    updated["id"] = str(updated["_id"])
    return updated


@router.put("/change-password")
async def change_password(payload: ChangePasswordRequest, current_user: dict = Depends(get_current_user)):
    """Login hone wale user ka password badalta hai (current password verify karne ke baad)."""
    if not verify_password(payload.current_password, current_user["hashed_password"]):
        raise HTTPException(status_code=400, detail="Current password ghalat hai")

    if len(payload.new_password) < 6:
        raise HTTPException(status_code=400, detail="Naya password kam az kam 6 characters ka hona chahiye")

    new_hashed = hash_password(payload.new_password)
    await users_collection.update_one(
        {"_id": ObjectId(current_user["_id"])}, {"$set": {"hashed_password": new_hashed}}
    )
    return {"message": "Password successfully change ho gaya"}


PROFILE_UPLOAD_DIR = "static/uploads/profiles"
os.makedirs(PROFILE_UPLOAD_DIR, exist_ok=True)


@router.post("/profile-picture")
async def upload_profile_picture(
    file: UploadFile = File(...), current_user: dict = Depends(get_current_user)
):
    """Customer apni profile picture upload kar sakta hai."""
    allowed_ext = {".jpg", ".jpeg", ".png", ".webp"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail="Only jpg, jpeg, png, webp images are allowed")

    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(PROFILE_UPLOAD_DIR, filename)

    contents = await file.read()
    with open(filepath, "wb") as f:
        f.write(contents)

    image_url = f"/static/uploads/profiles/{filename}"
    await users_collection.update_one(
        {"_id": ObjectId(current_user["_id"])}, {"$set": {"profile_picture_url": image_url}}
    )

    return {"message": "Profile picture uploaded", "profile_picture_url": image_url}
