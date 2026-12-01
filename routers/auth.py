from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from models.user import User
from settings.db import get_db
from schemas.user import UserCreate, UserResponse, TokenResponse
from utils.security import security, verify_password, get_password_hash

router = APIRouter(tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    email = user_data.email.strip().lower()

    result = await db.execute(
        select(User).where(User.email == email)
    )

    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    if len(user_data.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Password is too long"
        )

    user = User(
        name=user_data.name,
        email=email,
        password_hash=get_password_hash(user_data.password),
        phone=user_data.phone,
        is_active=True,
        role="user"
    )

    db.add(user)

    try:
        await db.flush()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="User already exists"
        )

    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(User).where(
            User.email == credentials.username.strip().lower()
        )
    )

    user = result.scalar_one_or_none()

    if not user or not verify_password(
        credentials.password, user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User is inactive"
        )

    access_token = security.create_access_token(
        uid=str(user.id)
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }