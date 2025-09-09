from fastapi import FastAPI
from app.core.config import settings
from app.core.logging import logger
from app.core.database import connect_to_mongo, close_mongo_connection
from app.api.routes_health import router as health_router
from app.api.routes_mongodb import router as mongodb_router
# from app.api.routes_items import router as items_router
from app.api.routes_upload import router as upload_router
from app.api import routes_items
from app.api.routes_vectors import router as vector_router


def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.PROJECT_VERSION,
        docs_url=f"{settings.API_PREFIX}/docs",
        redoc_url=f"{settings.API_PREFIX}/redoc",
        openapi_url=f"{settings.API_PREFIX}/openapi.json"
    )

    application.include_router(health_router, prefix=settings.API_PREFIX, tags=["Health"])
    application.include_router(mongodb_router, prefix=f"{settings.API_PREFIX}/mongodb", tags=["MongoDB"])
    # application.include_router(items_router, prefix=settings.API_PREFIX)
    application.include_router(upload_router, prefix=settings.API_PREFIX, tags=["Files"])
    application.include_router(routes_items.router, prefix=f"{settings.API_PREFIX}", tags=["Chatbot"])
    application.include_router(vector_router, prefix=f"{settings.API_PREFIX}/vectors", tags=["Vectors"])


    @application.on_event("startup")
    async def startup_event():
        logger.info("Application startup")
        # Initialize MongoDB connection
        await connect_to_mongo()
        # Initialize other services here (e.g., vector DB connections)

    @application.on_event("shutdown")
    async def shutdown_event():
        logger.info("Application shutdown")
        # Close MongoDB connection
        await close_mongo_connection()
        # Close other service connections here

    return application

app = create_application()