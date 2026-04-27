from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.database import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.models.auth_schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    ChangePasswordRequest,
)
from bson import ObjectId
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["authentication"])
security = HTTPBearer()


# ==================== AUTH DEPENDENCY ====================

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Get current authenticated user"""
    token = credentials.credentials

    payload = decode_access_token(token)

    if not payload or "user_id" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    db = get_db()

    try:
        user = await db["users"].find_one(
            {"_id": ObjectId(payload["user_id"])}
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user


# ==================== REGISTER ====================

@router.post("/register", response_model=TokenResponse)
async def register(request: RegisterRequest):
    db = get_db()

    existing_user = await db["users"].find_one({"email": request.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    hashed_password = hash_password(request.password)

    user_doc = {
        "email": request.email,
        "password": hashed_password,
        "full_name": request.full_name,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }

    result = await db["users"].insert_one(user_doc)
    user_id = str(result.inserted_id)

    access_token = create_access_token(user_id, request.email)

    logger.info(f"New user registered: {request.email}")

    return TokenResponse(
        access_token=access_token,
        user_id=user_id,
        email=request.email,
        full_name=request.full_name,
    )


# ==================== LOGIN ====================

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    db = get_db()

    user = await db["users"].find_one({"email": request.email})

    if not user or not verify_password(request.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user_id = str(user["_id"])
    access_token = create_access_token(user_id, user["email"])

    logger.info(f"User logged in: {request.email}")

    return TokenResponse(
        access_token=access_token,
        user_id=user_id,
        email=user["email"],
        full_name=user["full_name"],
    )


# ==================== GET PROFILE ====================

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
):
    return UserResponse(
        _id=str(current_user["_id"]),
        email=current_user["email"],
        full_name=current_user["full_name"],
        created_at=current_user["created_at"],
        updated_at=current_user["updated_at"],
    )


# ==================== CHANGE PASSWORD ====================

@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
):
    db = get_db()

    if not verify_password(request.current_password, current_user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect",
        )

    hashed_new_password = hash_password(request.new_password)

    await db["users"].update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "password": hashed_new_password,
                "updated_at": datetime.utcnow(),
            }
        },
    )

    logger.info(f"Password changed: {current_user['email']}")

    return {"message": "Password changed successfully"}


# ==================== LOGOUT ====================

@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    logger.info(f"User logged out: {current_user['email']}")
    return {"message": "Logged out successfully"}