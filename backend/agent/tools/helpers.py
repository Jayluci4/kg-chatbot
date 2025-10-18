"""
Helper functions for Neo4j query tools
"""

from typing import List
from .fuzzy_matching import fuzzy_find_sectors


def extract_sector_keywords(search_term: str) -> List[str]:
    """
    Extract keywords from user search term for sector matching.
    Smart keyword extraction without hardcoding sectors.

    Examples:
        "healthtech" -> ["health"]
        "fintech" -> ["financial", "payment", "lending", "wealth"]
        "edtech" -> ["education"]
        "e-commerce" -> ["commerce", "ecommerce"]
        "AI" -> ["artificial intelligence"]
        "blockchain" -> ["blockchain"]
    """
    term_clean = search_term.lower().strip().replace("-", "").replace(" ", "")

    # Special cases for common abbreviations
    abbreviations = {
        "ai": ["artificial intelligence"],
        "ml": ["machine learning"],
        "ar": ["augmented reality"],
        "vr": ["virtual reality"],
        "iot": ["internet of things"],
        "saas": ["software"],
    }

    if term_clean in abbreviations:
        return abbreviations[term_clean]

    # Handle tech sector search terms
    # For common "tech" suffixes, we expand to related keywords
    if term_clean.endswith("tech") and len(term_clean) > 4:
        root = term_clean[:-4]

        # Map common roots to better keywords
        keyword_expansions = {
            "fin": ["financial", "payment", "lending", "wealth"],
            "ed": ["education"],
            "health": ["health"],
            "agri": ["agricultural", "agritech"],
            "food": ["food"],
            "auto": ["auto"],
            "prop": ["property", "real estate"],
            "insur": ["insurance"],
            "hr": ["hrtech"],
            "mar": ["marketing", "martech"],
            "ad": ["adtech"],
            "cyber": ["cyber"],
            "climate": ["climate"],
            "clean": ["clean"],
            "bio": ["bio"],
            "med": ["medical", "med"],
        }

        if root in keyword_expansions:
            return keyword_expansions[root]

        return [root]

    # Handle "e-commerce" and variations
    if "commerce" in term_clean:
        return ["commerce", "ecommerce"]

    # Default: return the term as-is
    return [term_clean]


async def find_matching_sectors_async(neo4j, search_term: str) -> List[str]:
    """
    Find all sectors in the KG that match the search term.
    Uses enhanced fuzzy matching with synonyms and typo tolerance.

    Args:
        neo4j: Neo4j connection instance
        search_term: User's search term (e.g., "healthtech", "fintech", "fintch" with typo)

    Returns:
        List of actual sector names from the KG
    """
    # Use the comprehensive fuzzy matching from fuzzy_matching.py
    # This handles synonyms, typos, abbreviations, and variations
    matching_sectors = await fuzzy_find_sectors(neo4j, search_term, limit=50)

    return matching_sectors if matching_sectors else []
