"""
Ye dependency har protected API mein use hogi taa ke pata chale
request bhejne wala user login hai ya nahi (JWT token check karke).
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId

from app.utils.security import decode_access_token
from app.database import users_collection, token_blacklist_collection

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token, please login again",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Check karo ke token logout ke time blacklist to nahi kiya gaya
    blacklisted = await token_blacklist_collection.find_one({"token": token})
    if blacklisted:
        raise credentials_exception

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    user = await users_collection.find_one({"_id": ObjectId(user_id)})
    if user is None:
        raise credentials_exception

    user["_id"] = str(user["_id"])
    return user


async def get_current_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """
    Ye dependency check karti hai ke login hone wala user 'admin' hai ya nahi.
    Admin panel ki har API is dependency ko use karegi taa ke normal customer
    admin routes access na kar sake, chahe uske paas valid login token hi kyun na ho.
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. Admin privileges required.",
        )
    return current_user
