"""
Search tools for Pydantic AI agent
Simplified implementations for Phase 1 proof-of-concept
"""

import re
from pydantic import BaseModel, Field
from typing import Optional
from pydantic_ai import RunContext
from .helpers import find_matching_sectors_async
from .fuzzy_matching import fuzzy_find_person, fuzzy_find_company, fuzzy_find_investor, fuzzy_find_sectors, fuzzy_find_metros


def sanitize_fulltext_query(query: str) -> str:
    """
    Sanitize user input for Neo4j fulltext search.
    Removes special characters that can cause Lucene parse errors.
    """
    # Remove or escape special Lucene characters: + - && || ! ( ) { } [ ] ^ " ~ * ? : \ /
    # Keep alphanumeric, spaces, and basic punctuation
    sanitized = re.sub(r'[^\w\s\-\']', ' ', query)
    # Remove extra whitespace
    sanitized = ' '.join(sanitized.split())
    # If empty after sanitization, return a safe default
    return sanitized.strip() or "invalid_query"


class SearchPersonInput(BaseModel):
    """Input for search_person tool"""
    name: str = Field(..., description="Person's name to search for")
    limit: int = Field(10, description="Maximum number of results")


class SearchInvestorsInput(BaseModel):
    """Input for search_investors_by_sector tool"""
    sector: str = Field(..., description="Sector to search for (e.g., FinTech, EdTech)")
    stage: Optional[str] = Field(None, description="Investment stage (e.g., Seed, Series A)")
    metro: Optional[str] = Field(None, description="Metro region (e.g., Bengaluru Metro)")
    limit: int = Field(20, description="Maximum number of results")


class WarmIntroInput(BaseModel):
    """Input for find_warm_intro_to_investor tool"""
    investor_name: str = Field(..., description="Name of investor or VC firm to get intro to")


async def search_person_impl(ctx: RunContext[dict], input: SearchPersonInput) -> str:
    """
    Search for people by name in the startup ecosystem.

    Returns formatted results with LinkedIn profiles and affiliations.
    """
    neo4j = ctx.deps["neo4j"]

    # Sanitize input for fulltext search
    sanitized_name = sanitize_fulltext_query(input.name)

    # Fulltext search on person names
    query = """
    CALL db.index.fulltext.queryNodes("person_name_ft", $name)
    YIELD node, score
    WITH node, score
    LIMIT $limit

    MATCH (p:Person)
    WHERE elementId(p) = elementId(node)

    OPTIONAL MATCH (p)-[r:WORKS_AT]->(org)
    WHERE (r.valid_to = 'current' OR r.valid_to = '' OR r.valid_to IS NULL)

    // Check if person is also an investor
    OPTIONAL MATCH (inv:Investor)
    WHERE toLower(inv.investor_name) = toLower(p.name)

    WITH p, inv, score,
         collect(DISTINCT {
             name: COALESCE(org.company_name, org.investor_name),
             role: r.role
         }) AS affiliations

    RETURN p.name AS name,
           p.linkedin AS linkedin,
           p.cross_entity AS is_super_connector,
           inv.investor_type AS investor_type,
           affiliations,
           score
    ORDER BY score DESC
    """

    results = await neo4j.run_query_async(query, {
        "name": sanitized_name,
        "limit": input.limit
    })

    # If fulltext returns few/no results, try fuzzy matching
    if not results or len(results) < 3:
        fuzzy_results = await fuzzy_find_person(neo4j, input.name, limit=input.limit)

        if fuzzy_results:
            # Convert fuzzy results to same format as fulltext results
            for fr in fuzzy_results:
                # Check if not already in results
                if not any(r['name'] == fr['name'] for r in (results or [])):
                    # Get full person data
                    person_query = """
                    MATCH (p:Person {name: $name})
                    OPTIONAL MATCH (p)-[r:WORKS_AT]->(org)
                    WHERE (r.valid_to = 'current' OR r.valid_to = '' OR r.valid_to IS NULL)
                    OPTIONAL MATCH (inv:Investor)
                    WHERE toLower(inv.investor_name) = toLower(p.name)
                    WITH p, inv, collect(DISTINCT {
                        name: COALESCE(org.company_name, org.investor_name),
                        role: r.role
                    }) AS affiliations
                    RETURN p.name AS name,
                           p.linkedin AS linkedin,
                           p.cross_entity AS is_super_connector,
                           inv.investor_type AS investor_type,
                           affiliations
                    """
                    person_data = await neo4j.run_query_async(person_query, {"name": fr['name']})
                    if person_data:
                        if not results:
                            results = []
                        results.extend(person_data)

    if not results:
        return f"Person not found. No people found matching '{input.name}'.\\n\\nTry:\\n- Using partial names (first or last name only)\\n- Checking spelling\\n- Searching for their company or investor firm instead"

    # Format results
    people = []
    for r in results:
        name = r["name"]
        linkedin = r["linkedin"] or "No LinkedIn"
        investor_type = r["investor_type"]
        affiliations = r["affiliations"]

        # Build person summary
        summary = f"**{name}**"

        # Add investor badge if applicable
        if investor_type:
            summary += f" [INVESTOR: {investor_type}]"

        # Add super connector badge
        if r.get("is_super_connector"):
            summary += " [SUPER CONNECTOR]"

        summary += f"\\nLinkedIn: {linkedin}"

        # Add affiliations
        if affiliations and any(a.get("name") for a in affiliations):
            roles = [f"{a['role']} at {a['name']}" for a in affiliations if a.get("name")]
            if roles:
                summary += f"\\nCurrent: {', '.join(roles[:3])}"

        people.append(summary)

    return f"Found {len(results)} people matching '{input.name}':\\n\\n" + "\\n\\n".join(people)


async def search_investors_by_sector_impl(ctx: RunContext[dict], input: SearchInvestorsInput) -> str:
    """
    Find investors who invest in a specific sector.

    Returns list of investors with portfolio size, type, and stage preferences.
    """
    neo4j = ctx.deps["neo4j"]

    # Build query with optional filters
    stage_filter = ""
    metro_filter = ""
    params = {
        "sector": input.sector,
        "limit": input.limit
    }

    if input.stage:
        stage_filter = "AND i.stage_preferences CONTAINS $stage"
        params["stage"] = input.stage

    if input.metro:
        # Use fuzzy metro matching for variations (bangalore -> Bengaluru)
        matching_metros = await fuzzy_find_metros(neo4j, input.metro)
        if matching_metros:
            # Use IN clause with all variations
            metro_filter = "AND i.metro_region IN $metros"
            params["metros"] = matching_metros
        else:
            # Fallback to exact match
            metro_filter = "AND i.metro_region = $metro"
            params["metro"] = input.metro

    query = f"""
    MATCH (i:Investor)
    WHERE $sector IN i.sectors
      {stage_filter}
      {metro_filter}
      AND i.recency_score > 0.3

    RETURN i.investor_name AS name,
           i.investor_type AS type,
           i.portfolio_size AS portfolio_size,
           i.metro_region AS metro,
           i.stage_preferences AS stages,
           i.recency_score AS recency
    ORDER BY i.recency_score DESC, i.portfolio_size DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        filters_desc = f"in {input.sector}"
        if input.stage:
            filters_desc += f" at {input.stage} stage"
        if input.metro:
            filters_desc += f" in {input.metro}"

        return f"Investors not found. No active investors found {filters_desc}.\\n\\nTry:\\n- Broader sector terms\\n- Removing stage or metro filters\\n- Check sector spelling"

    # Format results
    investors = []
    for r in results:
        name = r["name"]
        inv_type = r["type"]
        portfolio = r["portfolio_size"] or 0
        metro = r["metro"] or "N/A"
        stages = r["stages"] or "N/A"
        recency = r["recency"]

        # Activity indicator
        activity = "Very Active" if recency >= 0.8 else "Active" if recency >= 0.5 else "Moderately Active"

        summary = f"**{name}** ({inv_type})\\n"
        summary += f"  Portfolio: {portfolio} companies | Location: {metro}\\n"
        summary += f"  Stages: {stages} | Activity: {activity}"

        investors.append(summary)

    filters_desc = input.sector
    if input.stage:
        filters_desc += f" ({input.stage} stage)"
    if input.metro:
        filters_desc += f" in {input.metro}"

    return f"Found {len(results)} active investors in {filters_desc}:\\n\\n" + "\\n\\n".join(investors)


async def find_warm_intro_to_investor_impl(ctx: RunContext[dict], input: WarmIntroInput) -> str:
    """
    Find warm introduction paths to an investor through mutual connections.

    Uses super connectors and syndicate relationships to find optimal paths.
    """
    neo4j = ctx.deps["neo4j"]

    # Sanitize input for fulltext search
    sanitized_investor = sanitize_fulltext_query(input.investor_name)

    query = """
    CALL db.index.fulltext.queryNodes("investor_name_ft", $investor_name)
    YIELD node, score
    WITH node
    LIMIT 1

    MATCH (target:Investor)
    WHERE elementId(target) = elementId(node)

    // Find super connectors who worked at companies that this investor invested in
    MATCH path = (connector:Person)-[:WORKS_AT]->(c:Company)<-[:INVESTED_IN]-(target)
    WHERE connector.cross_entity = true

    WITH target, connector, c, count(*) as connection_strength
    ORDER BY connection_strength DESC
    LIMIT 5

    RETURN target.investor_name AS investor,
           connector.name AS super_connector,
           connector.linkedin AS linkedin,
           c.company_name AS company,
           connection_strength
    """

    results = await neo4j.run_query_async(query, {
        "investor_name": sanitized_investor
    })

    # If no results, try fuzzy matching
    if not results:
        fuzzy_investors = await fuzzy_find_investor(neo4j, input.investor_name, limit=3)
        if fuzzy_investors:
            # Try the top fuzzy match
            top_match = fuzzy_investors[0]
            retry_query = """
            MATCH (target:Investor {investor_name: $investor_name})
            MATCH path = (connector:Person)-[:WORKS_AT]->(c:Company)<-[:INVESTED_IN]-(target)
            WHERE connector.cross_entity = true
            WITH target, connector, c, count(*) as connection_strength
            ORDER BY connection_strength DESC
            LIMIT 5
            RETURN target.investor_name AS investor,
                   connector.name AS super_connector,
                   connector.linkedin AS linkedin,
                   c.company_name AS company,
                   connection_strength
            """
            results = await neo4j.run_query_async(retry_query, {"investor_name": top_match['name']})

    if not results:
        return f"Warm intro not found. No warm intro paths found to '{input.investor_name}'.\\n\\nThis could mean:\\n- Investor not in database\\n- No mutual connections discovered yet\\n- Try searching for the investor first to verify name"

    investor = results[0]["investor"]

    # Format paths
    paths = []
    for i, r in enumerate(results, 1):
        connector = r["super_connector"]
        linkedin = r["linkedin"] or "No LinkedIn"
        company = r["company"]

        path = f"Path {i}: Through **{connector}**\\n"
        path += f"  LinkedIn: {linkedin}\\n"
        path += f"  Connection: Both involved with {company}\\n"
        path += f"  Strength: {'Strong' if r['connection_strength'] > 3 else 'Moderate'}"

        paths.append(path)

    return f"Found {len(results)} warm intro path(s) to **{investor}**:\\n\\n" + "\\n\\n".join(paths) + "\\n\\nNext steps: Reach out to the connectors via LinkedIn to request introduction."


# =============================================================================
# BATCH 1: DISCOVERY & SEARCH TOOLS (6 additional tools)
# =============================================================================


class SearchInvestorsByStageInput(BaseModel):
    """Input for search_investors_by_stage tool"""
    stage: str = Field(..., description="Funding stage (e.g., 'Seed', 'Series A', 'Pre-seed', 'Series B')")
    sector: Optional[str] = Field(None, description="Optional sector filter (e.g., 'EdTech', 'FinTech')")
    limit: int = Field(10, description="Maximum number of results")


class FindCompanyInvestorsInput(BaseModel):
    """Input for find_company_investors tool"""
    company_name: str = Field(..., description="Name of the company")


class AnalyzeInvestorActivityInput(BaseModel):
    """Input for analyze_investor_activity tool"""
    investor_name: str = Field(..., description="Name of the investor")


class FindCoInvestorsInput(BaseModel):
    """Input for find_co_investors tool"""
    investor_name: str = Field(..., description="Name of the investor")
    min_co_investments: int = Field(3, description="Minimum number of co-investments to show")


class SearchCompaniesBySectorInput(BaseModel):
    """Input for search_companies_by_sector tool"""
    sector: str = Field(..., description="Sector name")
    limit: int = Field(10, description="Maximum number of results")


class GetInvestmentTrendsInput(BaseModel):
    """Input for get_investment_trends tool"""
    sector: Optional[str] = Field(None, description="Optional sector to filter by (e.g., 'EdTech', 'FinTech', 'Healthcare')")
    start_year: int = Field(2020, description="Start year for analysis (default: 2020)")


async def search_investors_by_stage_impl(ctx: RunContext[dict], input: SearchInvestorsByStageInput) -> str:
    """
    Find investors who invest in a specific funding stage.

    Useful when user asks: "Find Seed investors" or "Who invests in Series A?"
    """
    neo4j = ctx.deps["neo4j"]

    # Build query with optional sector filter
    sector_filter = ""
    params = {"stage": input.stage, "limit": input.limit}

    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'."
        sector_filter = """
        MATCH (i)-[inv:INVESTED_IN]->(c:Company)
        WHERE inv.company_sector_at_investment IN $sectors
        WITH i, count(DISTINCT c) AS sector_investments
        """
        params["sectors"] = matching_sectors

    query = f"""
    MATCH (i:Investor)
    WHERE i.stage_preferences IS NOT NULL
    AND toLower(i.stage_preferences) CONTAINS toLower($stage)
    {sector_filter}
    RETURN i.investor_name AS investor,
           i.investor_type AS type,
           i.stage_preferences AS stages
           {"   , sector_investments" if input.sector else ""}
    ORDER BY {"sector_investments DESC" if input.sector else "i.investor_name"}
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        if input.sector:
            return f"No investors found who invest in {input.stage} stage and {input.sector} sector."
        else:
            return f"No investors found who invest in {input.stage} stage."

    # Format results
    investors = []
    for r in results:
        if input.sector:
            investors.append(
                f"**{r['investor']}** ({r['type']})\\n"
                f"  Stages: {r['stages']}\\n"
                f"  {input.sector} investments: {r['sector_investments']}"
            )
        else:
            investors.append(
                f"**{r['investor']}** ({r['type']})\\n"
                f"  Stages: {r['stages']}"
            )

    title = f"Investors who invest in {input.stage}"
    if input.sector:
        title += f" in {input.sector}"

    return f"{title}:\\n\\n" + "\\n\\n".join(investors)


async def find_company_investors_impl(ctx: RunContext[dict], input: FindCompanyInvestorsInput) -> str:
    """
    Find all investors who invested in a specific company.

    Useful when user asks: "Who invested in Razorpay?" or "Show me investors in company X"
    """
    neo4j = ctx.deps["neo4j"]

    # Sanitize input for fulltext search
    sanitized_company = sanitize_fulltext_query(input.company_name)

    # Try fulltext search first for better performance
    try:
        search_results = await neo4j.search_fulltext_async("company_name_ft", sanitized_company, limit=1)
        if search_results and 'node' in search_results[0]:
            company_id = search_results[0]['node'].element_id
            query = """
            MATCH (c:Company)
            WHERE elementId(c) = $company_id
            MATCH (i:Investor)-[inv:INVESTED_IN]->(c)
            RETURN c.company_name AS company,
                   i.investor_name AS investor,
                   i.investor_type AS investor_type,
                   inv.event_date AS year,
                   inv.company_stage_at_investment AS stage
            ORDER BY inv.event_date DESC
            """
            results = await neo4j.run_query_async(query, {"company_id": company_id})
        else:
            results = []
    except Exception:
        # Fallback to traditional search
        query = """
        MATCH (c:Company)
        WHERE toLower(c.company_name) CONTAINS toLower($company_name)
        MATCH (i:Investor)-[inv:INVESTED_IN]->(c)
        RETURN c.company_name AS company,
               i.investor_name AS investor,
               i.investor_type AS investor_type,
               inv.event_date AS year,
               inv.company_stage_at_investment AS stage
        ORDER BY inv.event_date DESC
        """
        results = await neo4j.run_query_async(query, {"company_name": input.company_name})

    # If no results, try fuzzy matching
    if not results:
        fuzzy_companies = await fuzzy_find_company(neo4j, input.company_name, limit=3)
        if fuzzy_companies:
            # Try the top fuzzy match
            top_match = fuzzy_companies[0]
            query = """
            MATCH (c:Company {company_name: $company_name})
            MATCH (i:Investor)-[inv:INVESTED_IN]->(c)
            RETURN c.company_name AS company,
                   i.investor_name AS investor,
                   i.investor_type AS investor_type,
                   inv.event_date AS year,
                   inv.company_stage_at_investment AS stage
            ORDER BY inv.event_date DESC
            """
            results = await neo4j.run_query_async(query, {"company_name": top_match['name']})

    if not results:
        return f"No company found matching '{input.company_name}'. Try a different name or search for similar companies."

    company = results[0]['company']
    investors = []
    for r in results:
        investors.append(
            f"• {r['investor']} ({r['investor_type']}) - invested in {r['year']}" +
            (f" at {r['stage']} stage" if r['stage'] else "")
        )

    return f"Investors in **{company}**:\\n\\n" + "\\n".join(investors)


async def analyze_investor_activity_impl(ctx: RunContext[dict], input: AnalyzeInvestorActivityInput) -> str:
    """
    Get detailed analysis of an investor's activity and portfolio.

    Useful when user asks: "Tell me about Sequoia" or "What does investor X invest in?"
    """
    neo4j = ctx.deps["neo4j"]

    query = """
    MATCH (i:Investor)
    WHERE toLower(i.investor_name) CONTAINS toLower($investor_name)

    OPTIONAL MATCH (i)-[inv:INVESTED_IN]->(c:Company)

    WITH i,
         count(DISTINCT c) AS total_investments,
         collect(DISTINCT inv.company_sector_at_investment) AS sectors,
         min(inv.event_date) AS first_investment,
         max(inv.event_date) AS latest_investment,
         collect({company: c.company_name, year: inv.event_date, sector: inv.company_sector_at_investment}) AS investments

    RETURN i.investor_name AS investor,
           i.investor_type AS type,
           total_investments,
           sectors,
           first_investment,
           latest_investment,
           investments
    LIMIT 1
    """

    results = await neo4j.run_query_async(query, {"investor_name": input.investor_name})

    # If no results, try fuzzy matching
    if not results or not results[0].get('investor'):
        fuzzy_investors = await fuzzy_find_investor(neo4j, input.investor_name, limit=3)
        if fuzzy_investors:
            # Try the top fuzzy match
            top_match = fuzzy_investors[0]
            retry_query = """
            MATCH (i:Investor {investor_name: $investor_name})
            OPTIONAL MATCH (i)-[inv:INVESTED_IN]->(c:Company)
            WITH i,
                 count(DISTINCT c) AS total_investments,
                 collect(DISTINCT inv.company_sector_at_investment) AS sectors,
                 min(inv.event_date) AS first_investment,
                 max(inv.event_date) AS latest_investment,
                 collect({company: c.company_name, year: inv.event_date, sector: inv.company_sector_at_investment}) AS investments
            RETURN i.investor_name AS investor,
                   i.investor_type AS type,
                   total_investments,
                   sectors,
                   first_investment,
                   latest_investment,
                   investments
            """
            results = await neo4j.run_query_async(retry_query, {"investor_name": top_match['name']})

    if not results or not results[0].get('investor'):
        return f"No investor found matching '{input.investor_name}'."

    r = results[0]

    # Format response
    response = f"**{r['investor']}** ({r['type']})\\n\\n"
    response += f"Total Investments: {r['total_investments']}\\n"
    response += f"Active: {r['first_investment']} - {r['latest_investment']}\\n\\n"

    # Top sectors
    sector_counts = {}
    for inv in r['investments']:
        sector = inv['sector']
        if sector:
            sector_counts[sector] = sector_counts.get(sector, 0) + 1

    if sector_counts:
        top_sectors = sorted(sector_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        response += "Top Sectors:\\n"
        for sector, count in top_sectors:
            response += f"  {sector}: {count} investments\\n"

    # Recent investments
    recent = sorted([inv for inv in r['investments'] if inv['year']],
                   key=lambda x: x['year'], reverse=True)[:5]
    if recent:
        response += f"\\nRecent Investments:\\n"
        for inv in recent:
            response += f"  {inv['company']} ({inv['year']}) - {inv['sector']}\\n"

    return response


async def find_co_investors_impl(ctx: RunContext[dict], input: FindCoInvestorsInput) -> str:
    """
    Find investors who frequently co-invest with a given investor.

    Useful when user asks: "Who invests alongside Sequoia?" or "Find co-investors"
    """
    neo4j = ctx.deps["neo4j"]

    query = """
    MATCH (i:Investor)
    WHERE toLower(i.investor_name) CONTAINS toLower($investor_name)

    MATCH (i)-[r:CO_INVESTED_WITH]->(partner:Investor)
    WHERE r.co_investment_count >= $min_co_investments

    RETURN i.investor_name AS investor,
           partner.investor_name AS partner,
           partner.investor_type AS partner_type,
           r.co_investment_count AS co_investments
    ORDER BY r.co_investment_count DESC
    LIMIT 10
    """

    results = await neo4j.run_query_async(query, {
        "investor_name": input.investor_name,
        "min_co_investments": input.min_co_investments
    })

    if not results:
        return f"No co-investors found for '{input.investor_name}' with at least {input.min_co_investments} co-investments."

    investor = results[0]['investor']
    partners = []
    for r in results:
        partners.append(
            f"• {r['partner']} ({r['partner_type']}) - {r['co_investments']} co-investments"
        )

    return f"**{investor}** frequently co-invests with:\\n\\n" + "\\n".join(partners)


async def search_companies_by_sector_impl(ctx: RunContext[dict], input: SearchCompaniesBySectorInput) -> str:
    """
    Search for companies in a specific sector.

    Useful when user asks: "Show me EdTech companies" or "List FinTech startups"
    """
    neo4j = ctx.deps["neo4j"]

    # Step 1: Find matching sectors from KG (fuzzy matching)
    matching_sectors = await find_matching_sectors_async(neo4j, input.sector)

    if not matching_sectors:
        return f"No sectors found matching '{input.sector}'. Try broader terms."

    # Step 2: Use those sectors to find companies
    query = """
    MATCH (c:Company)-[r:IN_SECTOR]->(s:Sector)
    WHERE (r.valid_to = "" OR r.valid_to IS NULL)
    AND s.sector_name IN $sectors

    OPTIONAL MATCH (i:Investor)-[:INVESTED_IN]->(c)

    WITH c, s, count(DISTINCT i) AS investor_count
    RETURN c.company_name AS company,
           c.founded_year AS founded,
           s.sector_name AS sector,
           investor_count
    ORDER BY investor_count DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, {"sectors": matching_sectors, "limit": input.limit})

    if not results:
        return f"No companies found in sectors: {', '.join(matching_sectors[:3])}"

    companies = []
    for r in results:
        founded = r['founded'] if r['founded'] else 'N/A'
        companies.append(
            f"**{r['company']}** (Founded: {founded}, Sector: {r['sector']}) - {r['investor_count']} investors"
        )

    sector_list = ', '.join(matching_sectors[:3])
    if len(matching_sectors) > 3:
        sector_list += f" (+{len(matching_sectors)-3} more)"

    return f"Companies in {input.sector} (found {len(matching_sectors)} related sectors: {sector_list}):\\n\\n" + "\\n".join(companies)


async def get_investment_trends_impl(ctx: RunContext[dict], input: GetInvestmentTrendsInput) -> str:
    """
    Analyze investment trends over time, showing year-by-year investment counts.

    Useful when user asks: "Show investment trends in EdTech since 2021" or "How active was 2023?" or "Investment trends in FinTech"
    """
    neo4j = ctx.deps["neo4j"]

    # Step 1: Find matching sectors if sector is specified (fuzzy matching)
    sector_filter = ""
    params = {"start_year": input.start_year}

    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'. Try broader terms."

        sector_filter = "AND inv.company_sector_at_investment IN $sectors"
        params["sectors"] = matching_sectors

    # Step 2: Query for trends
    query = f"""
    MATCH (i:Investor)-[inv:INVESTED_IN]->(c:Company)
    WHERE inv.event_date >= $start_year
    {sector_filter}
    WITH inv.event_date AS year, count(*) AS investments
    ORDER BY year DESC
    RETURN year, investments
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No investment data found for the specified criteria. Try a different sector or year range."

    # Format title with sector info
    if input.sector:
        sector_list = ', '.join(matching_sectors[:3])
        if len(matching_sectors) > 3:
            sector_list += f" (+{len(matching_sectors)-3} more)"
        title = f"Investment trends in {input.sector} (found {len(matching_sectors)} related sectors: {sector_list})"
    else:
        title = "Overall investment trends"

    trends = [f"{title} (since {input.start_year}):\\n"]

    total = sum(r['investments'] for r in results)
    for r in results:
        trends.append(f"{r['year']}: {r['investments']} investments")

    trends.append(f"\\nTotal: {total} investments from {input.start_year} to present")

    return "\\n".join(trends)
