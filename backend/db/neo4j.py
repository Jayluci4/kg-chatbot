"""
Neo4j database connection with async support
"""

import os
from neo4j import GraphDatabase, AsyncGraphDatabase
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)


class Neo4jConnection:
    """Neo4j connection manager with both sync and async support"""

    def __init__(self):
        self.uri = os.getenv("NEO4J_URI")
        self.user = os.getenv("NEO4J_USER")
        self.password = os.getenv("NEO4J_PASSWORD")

        if not all([self.uri, self.user, self.password]):
            raise ValueError(
                "Missing Neo4j credentials. Set NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD in .env"
            )

        # Sync driver (for compatibility)
        self.driver = GraphDatabase.driver(
            self.uri, auth=(self.user, self.password)
        )

        # Async driver (for Pydantic AI)
        self.async_driver = AsyncGraphDatabase.driver(
            self.uri, auth=(self.user, self.password)
        )

        logger.info(f"[OK] Neo4j connection initialized: {self.uri}")

    def verify_connectivity(self) -> bool:
        """Verify Neo4j connection (sync)"""
        try:
            self.driver.verify_connectivity()
            logger.info("[OK] Neo4j connectivity verified")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Neo4j connection failed: {e}")
            return False

    def run_query(self, query: str, params: Optional[Dict] = None) -> List[Dict]:
        """
        Execute a Cypher query (sync)

        Args:
            query: Cypher query string
            params: Query parameters dictionary

        Returns:
            List of result dictionaries
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, params or {})
                records = [dict(record) for record in result]
                return records
        except Exception as e:
            logger.error(f"[ERROR] Query failed: {str(e)}")
            logger.error(f"[ERROR] Query: {query[:200]}...")
            logger.error(f"[ERROR] Params: {params}")
            raise Exception(f"Neo4j query failed: {str(e)}") from e

    async def run_query_async(
        self, query: str, params: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Execute a Cypher query (async)

        Args:
            query: Cypher query string
            params: Query parameters dictionary

        Returns:
            List of result dictionaries
        """
        try:
            async with self.async_driver.session() as session:
                result = await session.run(query, params or {})
                records = [dict(record) async for record in result]
                return records
        except Exception as e:
            logger.error(f"[ERROR] Async query failed: {str(e)}")
            logger.error(f"[ERROR] Query: {query[:200]}...")
            logger.error(f"[ERROR] Params: {params}")
            raise Exception(f"Neo4j async query failed: {str(e)}") from e

    def search_fulltext(
        self, index_name: str, search_term: str, limit: int = 50
    ) -> List[Dict]:
        """
        Use Neo4j fulltext index for fast text search (sync)

        Args:
            index_name: Name of fulltext index (e.g., 'investor_name_ft')
            search_term: Search query
            limit: Maximum results

        Returns:
            List of matching nodes with score
        """
        query = """
        CALL db.index.fulltext.queryNodes($index_name, $search_term)
        YIELD node, score
        RETURN node, score
        ORDER BY score DESC
        LIMIT $limit
        """
        return self.run_query(
            query,
            {"index_name": index_name, "search_term": search_term, "limit": limit},
        )

    async def search_fulltext_async(
        self, index_name: str, search_term: str, limit: int = 50
    ) -> List[Dict]:
        """
        Use Neo4j fulltext index for fast text search (async)

        Args:
            index_name: Name of fulltext index
            search_term: Search query
            limit: Maximum results

        Returns:
            List of matching nodes with score
        """
        query = """
        CALL db.index.fulltext.queryNodes($index_name, $search_term)
        YIELD node, score
        RETURN node, score
        ORDER BY score DESC
        LIMIT $limit
        """
        return await self.run_query_async(
            query,
            {"index_name": index_name, "search_term": search_term, "limit": limit},
        )

    def close(self):
        """Close all connections"""
        try:
            self.driver.close()
            logger.info("[OK] Neo4j driver closed")
        except Exception as e:
            logger.warning(f"[WARNING] Error closing Neo4j driver: {e}")

    async def close_async(self):
        """Close async connection"""
        try:
            await self.async_driver.close()
            logger.info("[OK] Async Neo4j driver closed")
        except Exception as e:
            logger.warning(f"[WARNING] Error closing async Neo4j driver: {e}")


# Global instance
neo4j_connection: Optional[Neo4jConnection] = None


def get_neo4j() -> Neo4jConnection:
    """Get or create Neo4j connection instance"""
    global neo4j_connection
    if neo4j_connection is None:
        neo4j_connection = Neo4jConnection()
    return neo4j_connection
