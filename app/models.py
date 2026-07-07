"""
==================================================
PHASE 1: DATABASE DESIGN (MongoDB Collections)
==================================================
Yahan har collection ka structure (schema) define kiya gaya hai.
MongoDB "schema-less" hota hai, lekin Pydantic se hum FastAPI mein
validation aur documentation ke liye structure define kar rahe hain.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from bson import ObjectId


# ---------- Helper: MongoDB ObjectId ko Pydantic ke sath use karne ke liye ----------
class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v, *args, **kwargs):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return str(v)


# ==================================================
# 1) USERS collection
# ==================================================
class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None
    role: str = "customer"   # "customer" ya "admin"
    profile_picture_url: Optional[str] = None
    favorite_food_ids: List[str] = Field(default_factory=list)


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserInDB(UserBase):
    id: str = Field(alias="_id")
    hashed_password: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(populate_by_name=True)


class UserOut(UserBase):
    id: str
    created_at: datetime


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


# ==================================================
# 2) CATEGORIES collection
# ==================================================
class CategoryBase(BaseModel):
    name: str                     # e.g. "Pizza", "Burgers", "Desi Food"
    image_url: Optional[str] = None
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryOut(CategoryBase):
    id: str


# ==================================================
# 3) FOODS collection
# ==================================================
class FoodBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    category_id: str              # reference -> categories._id
    image_url: Optional[str] = None
    is_available: bool = True
    rating: float = 0.0           # average rating (reviews se calculate)


class FoodCreate(FoodBase):
    pass


class FoodOut(FoodBase):
    id: str


# ==================================================
# 4) CART collection
#    Har user ki cart items alag document ke tor par store hongi
# ==================================================
class CartItemBase(BaseModel):
    user_id: str                  # reference -> users._id
    food_id: str                  # reference -> foods._id
    quantity: int = 1


class CartItemCreate(BaseModel):
    food_id: str
    quantity: int = 1


class CartItemUpdate(BaseModel):
    quantity: int


class CartItemOut(CartItemBase):
    id: str
    added_at: datetime


# ==================================================
# 5) ORDERS collection
# ==================================================
class OrderItem(BaseModel):
    food_id: str
    food_name: str
    price: float
    quantity: int


class OrderBase(BaseModel):
    user_id: str
    items: List[OrderItem]
    total_amount: float
    status: str = "pending"       # pending -> confirmed -> preparing -> out_for_delivery -> delivered -> cancelled
    delivery_address: str
    phone: Optional[str] = None
    notes: Optional[str] = None
    payment_method: str = "cash_on_delivery"   # cash_on_delivery | jazzcash | easypaisa | card
    coupon_code: Optional[str] = None
    delivery_code: Optional[str] = None   # customer ye code delivery rider ko deta hai; admin isay verify kar ke "delivered" mark karta hai


class OrderCreate(BaseModel):
    delivery_address: str
    phone: Optional[str] = None
    notes: Optional[str] = None
    payment_method: str = "cash_on_delivery"
    coupon_code: Optional[str] = None


class OrderOut(OrderBase):
    id: str
    created_at: datetime


# ==================================================
# 6) REVIEWS collection
# ==================================================
class ReviewBase(BaseModel):
    user_id: str
    food_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class ReviewCreate(BaseModel):
    food_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class ReviewOut(ReviewBase):
    id: str
    created_at: datetime


# ==================================================
# 7) COUPONS collection (optional)
# ==================================================
class CouponBase(BaseModel):
    code: str
    discount_percent: float
    max_discount: Optional[float] = None
    expiry_date: datetime
    is_active: bool = True


class CouponCreate(CouponBase):
    pass


class CouponOut(CouponBase):
    id: str


# ==================================================
# Auth helper schemas
# ==================================================
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
