from fastapi import FastAPI, HTTPException, status
from routers.auth import router as auth_router
from routers.products import router as products_router
from routers.auth import router as auth_router
from settings.db import ping

app = FastAPI()


@app.get("/")
def index_root():
    return {"message": "Hello World!"}


@app.get("/healthcheck", status_code=status.HTTP_200_OK)
async def db_healthcheck():
    is_alive = await ping()

    if not is_alive:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        )

    return {"status": "healthy", "database": "connected"}


app.include_router(products_router)
app.include_router(auth_router)
app.include_router(auth_router)