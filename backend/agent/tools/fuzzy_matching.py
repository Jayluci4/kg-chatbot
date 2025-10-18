"""
Comprehensive fuzzy matching utilities for all entity types
Handles typos, abbreviations, partial matches, and phonetic similarities
"""

from rapidfuzz import fuzz, process
from typing import List, Dict, Any, Optional, Tuple
import re


class FuzzyMatcher:
    """Centralized fuzzy matching for all entity types"""

    def __init__(self, neo4j):
        self.neo4j = neo4j

        # Common abbreviations and variations
        self.company_abbreviations = {
            "pvt": "private",
            "ltd": "limited",
            "llc": "limited liability company",
            "inc": "incorporated",
            "corp": "corporation",
            "co": "company",
        }

        self.metro_variations = {
            "bangalore": ["bengaluru", "bangalore", "bengaluru metro", "bangalore metro"],
            "bengaluru": ["bengaluru", "bangalore", "bengaluru metro", "bangalore metro"],
            "bombay": ["mumbai", "bombay", "mumbai metro"],
            "mumbai": ["mumbai", "bombay", "mumbai metro"],
            "delhi": ["delhi", "new delhi", "delhi ncr", "delhi metro"],
            "ncr": ["delhi ncr", "national capital region", "delhi"],
            "madras": ["chennai", "madras", "chennai metro"],
            "chennai": ["chennai", "madras", "chennai metro"],
            "calcutta": ["kolkata", "calcutta", "kolkata metro"],
            "kolkata": ["kolkata", "calcutta", "kolkata metro"],
            "pune": ["pune", "poona", "pune metro"],
            "hyderabad": ["hyderabad", "hyderabad metro", "cyberabad"],
        }

        # Sector synonyms and related terms (enhanced from helpers.py)
        self.sector_synonyms = {
            "fintech": ["financial", "payment", "lending", "neobanking", "wealth", "insurtech", "banking", "finance", "payments"],
            "financial": ["fintech", "payment", "lending", "banking", "finance", "wealth"],
            "edtech": ["education", "learning", "e-learning", "online education", "educational"],
            "education": ["edtech", "learning", "e-learning", "educational"],
            "healthtech": ["healthcare", "health", "medical", "telemedicine", "medtech", "biotech"],
            "healthcare": ["healthtech", "health", "medical", "medtech"],
            "ecommerce": ["e-commerce", "retail", "marketplace", "online retail", "shopping"],
            "retail": ["ecommerce", "e-commerce", "marketplace", "shopping"],
            "saas": ["software", "enterprise software", "b2b software", "cloud"],
            "software": ["saas", "enterprise software", "b2b software", "tech"],
            "ai": ["artificial intelligence", "machine learning", "ml", "deep learning", "ai/ml"],
            "ml": ["machine learning", "ai", "artificial intelligence", "ai/ml"],
            "logistics": ["supply chain", "delivery", "warehousing", "transportation"],
            "foodtech": ["food", "food delivery", "restaurant", "food and beverage"],
            "agritech": ["agriculture", "farming", "agri", "agricultural"],
            "proptech": ["real estate", "property", "housing"],
            "mobility": ["transportation", "ride sharing", "ev", "electric vehicle", "automotive"],
            "gaming": ["games", "esports", "game development"],
            "media": ["content", "entertainment", "digital media", "streaming"],
            "fashion": ["apparel", "clothing", "lifestyle", "beauty"],
            "travel": ["tourism", "hospitality", "travel tech", "booking"],
            "legal": ["legaltech", "law", "compliance"],
            "hr": ["hrtech", "recruitment", "talent", "human resources"],
            "marketing": ["martech", "advertising", "adtech", "digital marketing"],
            "cybersecurity": ["security", "infosec", "cyber", "information security"],
            "blockchain": ["crypto", "cryptocurrency", "web3", "defi", "nft"],
            "iot": ["internet of things", "connected devices", "smart devices"],
            "cleantech": ["clean energy", "renewable", "sustainability", "green tech"],
            "social": ["social media", "social network", "community"],
        }

    async def fuzzy_match_person(
        self,
        query: str,
        limit: int = 10,
        min_score: int = 70
    ) -> List[Dict[str, Any]]:
        """
        Fuzzy match person names with typo tolerance and partial matching.

        Strategy:
        1. Try fulltext search first (fast, indexed)
        2. If < 3 results, do fuzzy matching on all person names
        3. Handle partial names (first/last name only)
        """
        # Step 1: Try fulltext search
        fulltext_query = f"""
        CALL db.index.fulltext.queryNodes("person_name_ft", $query)
        YIELD node, score
        WITH node, score
        LIMIT $limit
        MATCH (p:Person) WHERE elementId(p) = elementId(node)
        RETURN p.name AS name, p.linkedin AS linkedin, score
        ORDER BY score DESC
        """

        results = await self.neo4j.run_query_async(fulltext_query, {
            "query": self._sanitize_query(query),
            "limit": limit
        })

        # If fulltext found good results, return them
        if results and len(results) >= 3:
            return results

        # Step 2: Fallback to fuzzy matching on all names
        all_names_query = """
        MATCH (p:Person)
        RETURN p.name AS name, p.linkedin AS linkedin
        LIMIT 5000
        """

        all_people = await self.neo4j.run_query_async(all_names_query, {})

        if not all_people:
            return results or []

        # Use rapidfuzz to find similar names
        names = [person['name'] for person in all_people]
        fuzzy_matches = process.extract(
            query,
            names,
            scorer=fuzz.token_sort_ratio,
            limit=limit,
            score_cutoff=min_score
        )

        # Map back to full person data
        fuzzy_results = []
        for match_name, score, _ in fuzzy_matches:
            person_data = next((p for p in all_people if p['name'] == match_name), None)
            if person_data:
                fuzzy_results.append({
                    'name': person_data['name'],
                    'linkedin': person_data['linkedin'],
                    'score': score / 100.0  # Normalize to 0-1
                })

        # Merge fulltext and fuzzy results, deduplicate
        combined = {r['name']: r for r in results or []}
        for fr in fuzzy_results:
            if fr['name'] not in combined:
                combined[fr['name']] = fr

        return list(combined.values())[:limit]

    async def fuzzy_match_company(
        self,
        query: str,
        limit: int = 10,
        min_score: int = 70
    ) -> List[Dict[str, Any]]:
        """
        Fuzzy match company names with abbreviation handling.

        Examples:
        - "razorpay pvt ltd" matches "Razorpay Private Limited"
        - "rasorpay" (typo) matches "Razorpay"
        """
        # Normalize query (remove common abbreviations)
        normalized_query = self._normalize_company_name(query)

        # Step 1: Try fulltext search
        fulltext_query = f"""
        CALL db.index.fulltext.queryNodes("company_name_ft", $query)
        YIELD node, score
        WITH node, score
        LIMIT $limit
        MATCH (c:Company) WHERE elementId(c) = elementId(node)
        RETURN c.company_name AS name, c.founded_year AS founded_year, score
        ORDER BY score DESC
        """

        results = await self.neo4j.run_query_async(fulltext_query, {
            "query": self._sanitize_query(normalized_query),
            "limit": limit
        })

        if results and len(results) >= 3:
            return results

        # Step 2: Fuzzy matching fallback
        all_companies_query = """
        MATCH (c:Company)
        RETURN c.company_name AS name, c.founded_year AS founded_year
        LIMIT 3000
        """

        all_companies = await self.neo4j.run_query_async(all_companies_query, {})

        if not all_companies:
            return results or []

        names = [c['name'] for c in all_companies]
        fuzzy_matches = process.extract(
            normalized_query,
            names,
            scorer=fuzz.token_set_ratio,  # Better for company names with suffixes
            limit=limit,
            score_cutoff=min_score
        )

        fuzzy_results = []
        for match_name, score, _ in fuzzy_matches:
            company_data = next((c for c in all_companies if c['name'] == match_name), None)
            if company_data:
                fuzzy_results.append({
                    'name': company_data['name'],
                    'founded_year': company_data['founded_year'],
                    'score': score / 100.0
                })

        combined = {r['name']: r for r in results or []}
        for fr in fuzzy_results:
            if fr['name'] not in combined:
                combined[fr['name']] = fr

        return list(combined.values())[:limit]

    async def fuzzy_match_investor(
        self,
        query: str,
        limit: int = 10,
        min_score: int = 70
    ) -> List[Dict[str, Any]]:
        """
        Fuzzy match investor names (VC firms, angels).

        Examples:
        - "sequoya" (typo) matches "Sequoia Capital"
        - "accel" matches "Accel Partners"
        """
        normalized_query = self._normalize_company_name(query)

        # Step 1: Fulltext search
        fulltext_query = f"""
        CALL db.index.fulltext.queryNodes("investor_name_ft", $query)
        YIELD node, score
        WITH node, score
        LIMIT $limit
        MATCH (i:Investor) WHERE elementId(i) = elementId(node)
        RETURN i.investor_name AS name, i.investor_type AS type,
               i.portfolio_size AS portfolio_size, score
        ORDER BY score DESC
        """

        results = await self.neo4j.run_query_async(fulltext_query, {
            "query": self._sanitize_query(normalized_query),
            "limit": limit
        })

        if results and len(results) >= 3:
            return results

        # Step 2: Fuzzy fallback
        all_investors_query = """
        MATCH (i:Investor)
        RETURN i.investor_name AS name, i.investor_type AS type,
               i.portfolio_size AS portfolio_size
        LIMIT 2000
        """

        all_investors = await self.neo4j.run_query_async(all_investors_query, {})

        if not all_investors:
            return results or []

        names = [inv['name'] for inv in all_investors]
        fuzzy_matches = process.extract(
            normalized_query,
            names,
            scorer=fuzz.token_set_ratio,
            limit=limit,
            score_cutoff=min_score
        )

        fuzzy_results = []
        for match_name, score, _ in fuzzy_matches:
            investor_data = next((i for i in all_investors if i['name'] == match_name), None)
            if investor_data:
                fuzzy_results.append({
                    'name': investor_data['name'],
                    'type': investor_data['type'],
                    'portfolio_size': investor_data['portfolio_size'],
                    'score': score / 100.0
                })

        combined = {r['name']: r for r in results or []}
        for fr in fuzzy_results:
            if fr['name'] not in combined:
                combined[fr['name']] = fr

        return list(combined.values())[:limit]

    async def fuzzy_match_sector(self, query: str, limit: int = 10) -> List[str]:
        """
        Enhanced sector matching with synonyms and fuzzy matching.

        Examples:
        - "fintech" expands to ["FinTech", "Financial Services", "Payments", "Lending"]
        - "fin tech" (with space) still matches "FinTech"
        - "fintch" (typo) matches "FinTech"
        """
        query_lower = query.lower().strip()
        matched_sectors = set()

        # Step 1: Check direct synonyms
        if query_lower in self.sector_synonyms:
            matched_sectors.update(self.sector_synonyms[query_lower])
            matched_sectors.add(query_lower)

        # Step 2: Check if query matches any synonym value
        for sector_key, synonyms in self.sector_synonyms.items():
            for synonym in synonyms:
                if fuzz.ratio(query_lower, synonym) > 80:
                    matched_sectors.add(sector_key)
                    matched_sectors.update(synonyms)
                    break

        # Step 3: Get all sectors from database and fuzzy match
        all_sectors_query = """
        MATCH (s:Sector)
        RETURN DISTINCT s.sector_name AS sector_name
        """

        db_sectors = await self.neo4j.run_query_async(all_sectors_query, {})

        if db_sectors:
            sector_names = [s['sector_name'] for s in db_sectors]

            # Find close matches in database
            fuzzy_sector_matches = process.extract(
                query,
                sector_names,
                scorer=fuzz.token_set_ratio,
                limit=limit,
                score_cutoff=70
            )

            for match_name, score, _ in fuzzy_sector_matches:
                matched_sectors.add(match_name)

        # Step 4: If still no matches, try partial matching
        if not matched_sectors and db_sectors:
            sector_names = [s['sector_name'] for s in db_sectors]
            partial_matches = [
                name for name in sector_names
                if query_lower in name.lower() or name.lower() in query_lower
            ]
            matched_sectors.update(partial_matches[:limit])

        return list(matched_sectors)[:limit]

    async def fuzzy_match_metro(self, query: str) -> List[str]:
        """
        Match metro regions with common variations.

        Examples:
        - "bangalore" matches "Bengaluru Metro"
        - "ncr" matches "Delhi NCR"
        - "bombay" matches "Mumbai Metro"
        """
        query_lower = query.lower().strip()

        # Check predefined variations
        if query_lower in self.metro_variations:
            return self.metro_variations[query_lower]

        # Fuzzy match against all variations
        all_metro_names = []
        for variations in self.metro_variations.values():
            all_metro_names.extend(variations)

        matches = process.extract(
            query,
            all_metro_names,
            scorer=fuzz.ratio,
            limit=3,
            score_cutoff=75
        )

        matched_metros = [match[0] for match in matches]

        # Also try database lookup
        metro_query = """
        MATCH (i:Investor)
        WHERE i.metro_region IS NOT NULL
        RETURN DISTINCT i.metro_region AS metro
        """

        db_metros = await self.neo4j.run_query_async(metro_query, {})

        if db_metros:
            metro_names = [m['metro'] for m in db_metros]
            db_matches = process.extract(
                query,
                metro_names,
                scorer=fuzz.ratio,
                limit=2,
                score_cutoff=70
            )
            matched_metros.extend([match[0] for match in db_matches])

        # Deduplicate
        return list(set(matched_metros))[:5]

    def _normalize_company_name(self, name: str) -> str:
        """Remove common company suffixes and abbreviations"""
        name_lower = name.lower().strip()

        # Remove common suffixes
        for abbr, full in self.company_abbreviations.items():
            name_lower = re.sub(rf'\b{abbr}\.?\b', '', name_lower)
            name_lower = re.sub(rf'\b{full}\b', '', name_lower)

        return name_lower.strip()

    def _sanitize_query(self, query: str) -> str:
        """Sanitize for fulltext search (reuse from search_tools.py)"""
        sanitized = re.sub(r'[^\w\s\-\']', ' ', query)
        sanitized = ' '.join(sanitized.split())
        return sanitized.strip() or "invalid_query"


# Convenience functions for quick access

async def fuzzy_find_person(neo4j, query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Quick fuzzy person search"""
    matcher = FuzzyMatcher(neo4j)
    return await matcher.fuzzy_match_person(query, limit)


async def fuzzy_find_company(neo4j, query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Quick fuzzy company search"""
    matcher = FuzzyMatcher(neo4j)
    return await matcher.fuzzy_match_company(query, limit)


async def fuzzy_find_investor(neo4j, query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Quick fuzzy investor search"""
    matcher = FuzzyMatcher(neo4j)
    return await matcher.fuzzy_match_investor(query, limit)


async def fuzzy_find_sectors(neo4j, query: str, limit: int = 10) -> List[str]:
    """Quick fuzzy sector search with synonym expansion"""
    matcher = FuzzyMatcher(neo4j)
    return await matcher.fuzzy_match_sector(query, limit)


async def fuzzy_find_metros(neo4j, query: str) -> List[str]:
    """Quick fuzzy metro search with variations"""
    matcher = FuzzyMatcher(neo4j)
    return await matcher.fuzzy_match_metro(query)
