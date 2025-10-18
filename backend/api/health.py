"""
Health check endpoint for monitoring
"""

from fastapi import APIRouter
from datetime import datetime
import logging

from models.chat import HealthResponse
from db.neo4j import get_neo4j

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health() -> HealthResponse:
    """
    Health check endpoint.

    Returns:
        - status: 'healthy' or 'unhealthy'
        - neo4j_connected: True if Neo4j is reachable
        - timestamp: Current server time
        - version: API version
    """
    try:
        # Check Neo4j connectivity
        neo4j = get_neo4j()
        neo4j_ok = neo4j.verify_connectivity()

        status = "healthy" if neo4j_ok else "unhealthy"

        response = HealthResponse(
            status=status,
            neo4j_connected=neo4j_ok,
            timestamp=datetime.now(),
            version="0.1.0",
        )

        logger.info(f"[OK] Health check: {status}")
        return response

    except Exception as e:
        logger.error(f"[ERROR] Health check failed: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            neo4j_connected=False,
            timestamp=datetime.now(),
            version="0.1.0",
        )
