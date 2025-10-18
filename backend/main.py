"""
FastAPI application entry point for Startt Chatbot
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import sys

from api.chat import router as chat_router
from api.health import router as health_router
from db.neo4j import get_neo4j

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Startt Investor Network API",
    description="AI-powered chatbot for Indian startup investment ecosystem",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Next.js dev server
        "http://localhost:3001",  # Alternative port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(chat_router)
app.include_router(health_router)


@app.on_event("startup")
async def startup_event():
    """Initialize connections on startup"""
    logger.info("=" * 60)
    logger.info("[OK] Starting Startt Chatbot API v0.1.0")
    logger.info("=" * 60)

    try:
        # Initialize Neo4j connection
        neo4j = get_neo4j()
        connected = neo4j.verify_connectivity()

        if connected:
            logger.info("[OK] Neo4j connection verified")
        else:
            logger.error("[ERROR] Neo4j connection failed")
            raise Exception("Neo4j not available")

        logger.info("[OK] Startup complete. API ready to receive requests.")

    except Exception as e:
        logger.error(f"[ERROR] Startup failed: {str(e)}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("[OK] Shutting down API...")

    try:
        neo4j = get_neo4j()
        neo4j.close()
        await neo4j.close_async()
        logger.info("[OK] Neo4j connections closed")
    except Exception as e:
        logger.warning(f"[WARNING] Error during shutdown: {str(e)}")

    logger.info("[OK] Shutdown complete")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Startt Investor Network API",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
