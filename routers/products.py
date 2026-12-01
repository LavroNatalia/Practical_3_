import logging

from fastapi import APIRouter, Depends, HTTPException, status
from authx import TokenPayload
from sqlalchemy.ext.asyncio import AsyncSession

from schemas.product import ProductCreate, ProductRead, ProductUpdate
from services.products import ProductService, get_product_service
from utils.security import security
from settings.db import get_db
from models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/products", tags=["Products"])


async def get_current_user(
    token: TokenPayload = Depends(security.access_token_required),
    db: AsyncSession = Depends(get_db),
):
    try:
        user_id = int(token.sub)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    user = await db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User is inactive"
        )

    return user


async def require_admin(
    user: User = Depends(get_current_user),
):
    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )

    return user


@router.get(
    path="/",
    response_model=list[ProductRead],
)
async def get_products(
    product_service: ProductService = Depends(get_product_service),
):
    try:
        return await product_service.get_all()
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to get products")
        raise HTTPException(
            status_code=500,
            detail="Failed to get products",
        ) from exc


@router.get(
    path="/{product_id}",
    response_model=ProductRead,
)
async def get_product(
    product_id: int,
    product_service: ProductService = Depends(get_product_service),
):
    try:
        product = await product_service.get_by_id(
            product_id=product_id
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found",
            )

        return product

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to get product")
        raise HTTPException(
            status_code=500,
            detail="Failed to get product",
        ) from exc


@router.post(
    path="/",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_product(
    product_data: ProductCreate,
    product_service: ProductService = Depends(get_product_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return await product_service.create(data=product_data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to create product")
        raise HTTPException(
            status_code=500,
            detail="Failed to create product",
        ) from exc


@router.put(
    path="/{product_id}",
    response_model=ProductRead,
)
async def update_product(
    product_id: int,
    product_update: ProductUpdate,
    product_service: ProductService = Depends(get_product_service),
    current_user: User = Depends(get_current_user),
):
    try:
        product = await product_service.update(
            product_id=product_id,
            data=product_update,
        )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Product not found",
            )

        return product

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to update product")
        raise HTTPException(
            status_code=500,
            detail="Failed to update product",
        ) from exc


@router.delete(
    path="/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_product(
    product_id: int,
    product_service: ProductService = Depends(get_product_service),
    admin: User = Depends(require_admin),
):
    try:
        deleted = await product_service.delete(
            product_id=product_id
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Product not found",
            )

        return None

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to delete product")
        raise HTTPException(
            status_code=500,
            detail="Failed to delete product",
        ) from exc