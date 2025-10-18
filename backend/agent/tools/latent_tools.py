"""
Latent relationship and advanced pattern detection tools
Includes syndicates, temporal analysis, recommendations, and grants
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from pydantic_ai import RunContext
from .helpers import find_matching_sectors_async


# =============================================================================
# LATENT RELATIONSHIPS (5 tools)
# =============================================================================

class FindInvestorSyndicatesInput(BaseModel):
    investor: str = Field(..., description="Name of investor")
    min_co_investments: int = Field(20, description="Minimum co-investments threshold")


class FindEarlySignalInvestorsInput(BaseModel):
    sector: Optional[str] = Field(None, description="Optional sector filter")
    limit: int = Field(10, description="Maximum results")


class FindPortfolioPeersInput(BaseModel):
    company: str = Field(..., description="Company name")
    min_shared_investors: int = Field(5, description="Minimum shared investors")


class FindBridgeCompaniesInput(BaseModel):
    sector: Optional[str] = Field(None, description="Optional sector filter")
    limit: int = Field(10, description="Maximum results")


class FindCrossSectorInvestorsInput(BaseModel):
    sectors: Optional[List[str]] = Field(None, description="List of sectors to check")
    min_sectors: int = Field(5, description="Minimum sectors invested in")
    limit: int = Field(10, description="Maximum results")


# =============================================================================
# NEW LATENT PATTERNS (3 tools)
# =============================================================================

class FindSuperConnectorsInput(BaseModel):
    sector: Optional[str] = Field(None, description="Optional sector filter")
    min_connections: int = Field(2, description="Minimum investor connections")
    limit: int = Field(10, description="Maximum results")


class FindInvestorAlumniCompaniesInput(BaseModel):
    sector: Optional[str] = Field(None, description="Optional sector filter")
    min_alumni: int = Field(2, description="Minimum alumni who became investors")
    limit: int = Field(10, description="Maximum results")


class FindGeographicFlowsInput(BaseModel):
    from_metro: Optional[str] = Field(None, description="Source metro")
    to_metro: Optional[str] = Field(None, description="Target metro")
    min_investments: int = Field(50, description="Minimum investments")
    limit: int = Field(10, description="Maximum results")


# =============================================================================
# TEMPORAL ANALYSIS (4 tools)
# =============================================================================

class FindEmergingSyndicatesInput(BaseModel):
    since_year: int = Field(2023, description="Start year for analysis")
    min_recent_activity: int = Field(5, description="Minimum recent co-investments")
    limit: int = Field(10, description="Maximum results")


class FindTrendingSectorsInput(BaseModel):
    since_year: int = Field(2020, description="Start year for analysis")
    min_growth: int = Field(50, description="Minimum growth percentage")
    limit: int = Field(20, description="Maximum results")


class TrackInvestorEvolutionInput(BaseModel):
    investor_name: str = Field(..., description="Name of investor")
    since_year: int = Field(2015, description="Start year for tracking")


class FindHotInvestmentWindowsInput(BaseModel):
    sector: Optional[str] = Field(None, description="Optional sector filter")
    since_year: int = Field(2020, description="Start year")
    limit: int = Field(10, description="Maximum results")


# =============================================================================
# RECOMMENDATIONS (4 tools)
# =============================================================================

class PredictNextInvestorsInput(BaseModel):
    company_name: str = Field(..., description="Company name")
    limit: int = Field(10, description="Maximum predictions")


class RecommendPartnershipsInput(BaseModel):
    company_name: str = Field(..., description="Company name")
    sector: Optional[str] = Field(None, description="Optional sector filter")
    min_shared_investors: int = Field(3, description="Minimum shared investors")
    limit: int = Field(10, description="Maximum results")


class OptimizeWarmIntroPathInput(BaseModel):
    target_investor: str = Field(..., description="Target investor name")
    sector: Optional[str] = Field(None, description="Optional sector filter")
    limit: int = Field(5, description="Maximum paths")


class RecommendInvestorsForCompanyInput(BaseModel):
    sector: str = Field(..., description="Company sector")
    stage: Optional[str] = Field(None, description="Funding stage")
    location: Optional[str] = Field(None, description="Location")
    limit: int = Field(15, description="Maximum results")


# =============================================================================
# ALTERNATIVE FUNDING (1 tool)
# =============================================================================

class SearchGrantProgramsInput(BaseModel):
    sector: Optional[str] = Field(None, description="Sector filter")
    stage: Optional[str] = Field(None, description="Stage filter")
    limit: int = Field(10, description="Maximum results")


# Implementation functions (simplified versions - full Neo4j queries would be here)

async def find_investor_syndicates_impl(ctx: RunContext[dict], input: FindInvestorSyndicatesInput) -> str:
    """Find investor syndicates - investors who frequently co-invest."""
    neo4j = ctx.deps["neo4j"]

    query = """
    MATCH (i:Investor)
    WHERE toLower(i.investor_name) CONTAINS toLower($investor)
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
        "investor": input.investor,
        "min_co_investments": input.min_co_investments
    })

    if not results:
        return f"No syndicates found for '{input.investor}' with {input.min_co_investments}+ co-investments."

    investor = results[0]['investor']
    partners = []
    for r in results:
        partners.append(f"• {r['partner']} ({r['partner_type']}) - {r['co_investments']} co-investments")

    return f"**{investor}** frequently co-invests with (syndicates):\\n\\n" + "\\n".join(partners)


async def find_early_signal_investors_impl(ctx: RunContext[dict], input: FindEarlySignalInvestorsInput) -> str:
    """Find early signal investors - those who invest early in successful companies."""
    neo4j = ctx.deps["neo4j"]

    sector_filter = ""
    params = {"limit": input.limit}

    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if matching_sectors:
            sector_filter = "AND c.sectors && $sectors"
            params["sectors"] = matching_sectors

    query = f"""
    MATCH (i:Investor)-[r:INVESTED_IN]->(c:Company)
    WHERE r.company_stage_at_investment IN ['Pre-seed', 'Seed']
    {sector_filter}
    WITH i, count(DISTINCT c) AS early_investments
    WHERE early_investments >= 5
    RETURN i.investor_name AS investor,
           i.investor_type AS type,
           early_investments
    ORDER BY early_investments DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No early signal investors found."

    investors = []
    for r in results:
        investors.append(f"**{r['investor']}** ({r['type']}) - {r['early_investments']} early investments")

    return f"Early Signal Investors:\\n\\n" + "\\n".join(investors)


async def find_portfolio_peers_impl(ctx: RunContext[dict], input: FindPortfolioPeersInput) -> str:
    """Find portfolio peer companies with shared investors."""
    neo4j = ctx.deps["neo4j"]

    query = """
    MATCH (c:Company)
    WHERE toLower(c.company_name) CONTAINS toLower($company)
    WITH c LIMIT 1
    MATCH (c)<-[:INVESTED_IN]-(i:Investor)-[:INVESTED_IN]->(peer:Company)
    WHERE c <> peer
    WITH peer, count(DISTINCT i) AS shared_investors
    WHERE shared_investors >= $min_shared
    RETURN peer.company_name AS company,
           peer.founded_year AS founded,
           shared_investors
    ORDER BY shared_investors DESC
    LIMIT 10
    """

    results = await neo4j.run_query_async(query, {
        "company": input.company,
        "min_shared": input.min_shared_investors
    })

    if not results:
        return f"No portfolio peers found for '{input.company}' with {input.min_shared_investors}+ shared investors."

    peers = []
    for r in results:
        founded = r['founded'] if r['founded'] else 'N/A'
        peers.append(f"• **{r['company']}** (Founded: {founded}) - {r['shared_investors']} shared investors")

    return f"Portfolio peers of **{input.company}**:\\n\\n" + "\\n".join(peers)


async def find_bridge_companies_impl(ctx: RunContext[dict], input: FindBridgeCompaniesInput) -> str:
    """Find bridge companies connecting multiple investor networks."""
    neo4j = ctx.deps["neo4j"]

    query = """
    MATCH (c:Company)<-[:INVESTED_IN]-(i:Investor)
    WITH c, count(DISTINCT i) AS investor_count
    WHERE investor_count >= 10
    RETURN c.company_name AS company,
           c.founded_year AS founded,
           investor_count
    ORDER BY investor_count DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, {"limit": input.limit})

    if not results:
        return "No bridge companies found."

    companies = []
    for r in results:
        founded = r['founded'] if r['founded'] else 'N/A'
        companies.append(f"• **{r['company']}** (Founded: {founded}) - {r['investor_count']} investors")

    return "Bridge Companies (highly connected):\\n\\n" + "\\n".join(companies)


async def find_cross_sector_investors_impl(ctx: RunContext[dict], input: FindCrossSectorInvestorsInput) -> str:
    """Find investors who invest across multiple sectors."""
    neo4j = ctx.deps["neo4j"]

    query = """
    MATCH (i:Investor)
    WHERE size(i.sectors) >= $min_sectors
    RETURN i.investor_name AS investor,
           i.investor_type AS type,
           size(i.sectors) AS sector_count,
           i.sectors[0..5] AS sample_sectors
    ORDER BY sector_count DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, {
        "min_sectors": input.min_sectors,
        "limit": input.limit
    })

    if not results:
        return f"No cross-sector investors found with {input.min_sectors}+ sectors."

    investors = []
    for r in results:
        sectors = ', '.join(r['sample_sectors'][:3])
        investors.append(f"**{r['investor']}** ({r['type']})\\n  Sectors: {r['sector_count']} ({sectors}...)")

    return "Cross-Sector Investors:\\n\\n" + "\\n".join(investors)


# Simplified implementations for remaining tools (following same pattern)

async def find_super_connectors_impl(ctx: RunContext[dict], input: FindSuperConnectorsInput) -> str:
    """Find TRUE super connectors - people in ALL 3 contexts (Company + VC/PE + Angel)."""
    neo4j = ctx.deps["neo4j"]

    params = {"min_connections": input.min_connections, "limit": input.limit}

    # Build sector filter
    sector_filter = ""
    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'"
        sector_filter = """
        MATCH (p)-[:WORKS_AT]->(:Company)-[:IN_SECTOR]->(:Sector)
        WHERE ANY(s IN $sectors WHERE s IN $sectors)
        WITH DISTINCT p
        """
        params["sectors"] = matching_sectors

    # Find TRUE super connectors: People in all 3 contexts
    query = f"""
    {sector_filter}
    // Context 1: Works at companies
    MATCH (p:Person)-[:WORKS_AT]->(c:Company)

    // Context 2: Works at VC/PE firms (not angels)
    MATCH (p)-[:WORKS_AT]->(vc:Investor)
    WHERE NOT toLower(vc.investor_type) CONTAINS 'angel'

    // Context 3: IS an angel investor (has matching Investor node)
    MATCH (angel:Investor {{investor_name: p.name}})
    WHERE toLower(angel.investor_type) CONTAINS 'angel'

    WITH DISTINCT p,
         collect(DISTINCT c.company_name)[0..3] AS companies,
         collect(DISTINCT vc.investor_name)[0..3] AS vc_firms,
         count(DISTINCT vc) AS investor_count

    WHERE investor_count >= $min_connections

    RETURN p.name AS name,
           p.linkedin AS linkedin,
           companies,
           vc_firms,
           investor_count AS vc_connections,
           'Company Team + VC/PE Team + Angel' AS contexts
    ORDER BY investor_count DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        # Fallback to broader definition (just company + investor)
        fallback_query = f"""
        {sector_filter}
        MATCH (p:Person)-[:WORKS_AT]->(c:Company)
        MATCH (p)-[:WORKS_AT]->(i:Investor)

        WITH DISTINCT p,
             collect(DISTINCT c.company_name)[0..3] AS companies,
             collect(DISTINCT i.investor_name)[0..3] AS investors,
             count(DISTINCT i) AS investor_count

        WHERE investor_count >= $min_connections

        RETURN p.name AS name,
               p.linkedin AS linkedin,
               companies,
               investors AS vc_firms,
               investor_count AS vc_connections,
               'Company Team + Investor Team' AS contexts
        ORDER BY investor_count DESC
        LIMIT $limit
        """
        results = await neo4j.run_query_async(fallback_query, params)

        if not results:
            return f"No super connectors found with at least {input.min_connections} connections{' in ' + input.sector if input.sector else ''}."

    # Format output
    connectors = []
    for r in results:
        companies_str = ", ".join(r['companies'])
        vc_str = ", ".join(r['vc_firms'][:3])
        linkedin = f"linkedin.com/in/{r['linkedin'].split('/')[-1]}" if r['linkedin'] else "N/A"

        connectors.append(
            f"**{r['name']}** [SUPER CONNECTOR]\\n"
            f"  Contexts: {r['contexts']}\\n"
            f"  VC Connections: {r['vc_connections']}\\n"
            f"  Companies: {companies_str}\\n"
            f"  VC Firms: {vc_str}\\n"
            f"  LinkedIn: {linkedin}"
        )

    title = f"TRUE Super Connectors{' in ' + input.sector if input.sector else ''} (Triangle Network bridges):"
    return f"{title}\\n\\n" + "\\n\\n".join(connectors)


async def find_investor_alumni_companies_impl(ctx: RunContext[dict], input: FindInvestorAlumniCompaniesInput) -> str:
    """Find companies whose employees became investors."""
    neo4j = ctx.deps["neo4j"]

    params = {"min_alumni": input.min_alumni, "limit": input.limit}

    # Build query with optional sector filter
    sector_filter = ""
    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'"
        sector_filter = """
        MATCH (c)-[r:IN_SECTOR]->(s:Sector)
        WHERE s.sector_name IN $sectors
          AND (r.valid_to = "" OR r.valid_to IS NULL)
        WITH DISTINCT c
        """
        params["sectors"] = matching_sectors

    query = f"""
    {sector_filter}
    MATCH (c:Company)
    WHERE c.produces_investors = true
      AND c.alumni_investor_count >= $min_alumni
    RETURN c.company_name AS company,
           c.founded_year AS founded,
           c.alumni_investor_count AS alumni_count,
           c.alumni_strength AS strength,
           c.investor_alumni_list[0..5] AS sample_alumni,
           c.alumni_names[0..5] AS alumni_names
    ORDER BY c.alumni_investor_count DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No companies found with at least {input.min_alumni} alumni who became investors{' in ' + input.sector if input.sector else ''}."

    companies = []
    for r in results:
        founded_str = f" (founded {r['founded']})" if r['founded'] else ""
        alumni_str = ", ".join(r['sample_alumni'][:3]) if r['sample_alumni'] else "N/A"
        companies.append(
            f"**{r['company']}**{founded_str}\\n"
            f"  Alumni investors: {r['alumni_count']}\\n"
            f"  Alumni strength: {r['strength']}\\n"
            f"  Became investors at: {alumni_str}..."
        )

    title = f"Companies producing investors{' in ' + input.sector if input.sector else ''} (talent pipelines):"
    return f"{title}\\n\\n" + "\\n\\n".join(companies)


async def find_geographic_flows_impl(ctx: RunContext[dict], input: FindGeographicFlowsInput) -> str:
    """Analyze cross-metro investment flows."""
    neo4j = ctx.deps["neo4j"]

    params = {"min_investments": input.min_investments, "limit": input.limit}

    # Build filters based on parameters
    filters = [
        "i.metro_region IS NOT NULL",
        "c.metro_region IS NOT NULL",
        "i.metro_region <> c.metro_region"
    ]

    if input.from_metro:
        filters.append("i.metro_region CONTAINS $from_metro")
        params["from_metro"] = input.from_metro
    if input.to_metro:
        filters.append("c.metro_region CONTAINS $to_metro")
        params["to_metro"] = input.to_metro

    where_clause = " AND ".join(filters)

    query = f"""
    MATCH (i:Investor)-[:INVESTED_IN]->(c:Company)
    WHERE {where_clause}
    WITH i.metro_region AS from_metro,
         c.metro_region AS to_metro,
         count(*) AS flow,
         count(DISTINCT i) AS unique_investors,
         count(DISTINCT c) AS unique_companies
    WHERE flow >= $min_investments
    RETURN from_metro,
           to_metro,
           flow,
           unique_investors,
           unique_companies
    ORDER BY flow DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        filters_desc = []
        if input.from_metro:
            filters_desc.append(f"from {input.from_metro}")
        if input.to_metro:
            filters_desc.append(f"to {input.to_metro}")
        filter_str = " " + " ".join(filters_desc) if filters_desc else ""
        return f"No geographic flows found{filter_str} with at least {input.min_investments} investments."

    flows = []
    for r in results:
        flows.append(
            f"**{r['from_metro']} -> {r['to_metro']}**\\n"
            f"  Investments: {r['flow']:,}\\n"
            f"  Investors: {r['unique_investors']}\\n"
            f"  Companies: {r['unique_companies']}"
        )

    title = "Geographic investment flows"
    if input.from_metro:
        title += f" from {input.from_metro}"
    if input.to_metro:
        title += f" to {input.to_metro}"
    title += ":"

    return f"{title}\\n\\n" + "\\n\\n".join(flows)


async def find_emerging_syndicates_impl(ctx: RunContext[dict], input: FindEmergingSyndicatesInput) -> str:
    """Find emerging syndicates - investor pairs with high recent co-investment activity."""
    neo4j = ctx.deps["neo4j"]

    params = {
        "since_year": input.since_year,
        "min_recent": input.min_recent_activity,
        "limit": input.limit
    }

    query = """
    // Find existing syndicates
    MATCH (i1:Investor)-[r:CO_INVESTED_WITH]->(i2:Investor)
    WHERE r.is_syndicate = true
      AND r.co_investment_count >= 10

    // Get recent co-investments
    MATCH (i1)-[inv1:INVESTED_IN]->(c:Company)<-[inv2:INVESTED_IN]-(i2)
    WHERE inv1.event_date >= $since_year

    WITH i1, i2,
         count(*) AS recent_count,
         r.co_investment_count AS total_count
    WHERE recent_count >= $min_recent

    // Calculate recency ratio
    WITH i1, i2, recent_count, total_count,
         (recent_count * 1.0 / total_count) AS recency_ratio

    RETURN i1.investor_name AS investor1,
           i1.investor_type AS type1,
           i2.investor_name AS investor2,
           i2.investor_type AS type2,
           recent_count,
           total_count,
           round(recency_ratio * 100) AS recency_pct
    ORDER BY recency_ratio DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No emerging syndicates found with at least {input.min_recent_activity} co-investments since {input.since_year}."

    syndicates = []
    for r in results:
        syndicates.append(
            f"**{r['investor1']} + {r['investor2']}**\\n"
            f"  Recent activity: {r['recent_count']} investments since {input.since_year}\\n"
            f"  Total history: {r['total_count']} investments\\n"
            f"  Recency ratio: {r['recency_pct']}% (high = emerging)"
        )

    return f"Emerging syndicates (active since {input.since_year}):\\n\\n" + "\\n\\n".join(syndicates)


async def find_trending_sectors_impl(ctx: RunContext[dict], input: FindTrendingSectorsInput) -> str:
    """Find trending sectors with increasing investment activity."""
    neo4j = ctx.deps["neo4j"]

    params = {
        "since_year": input.since_year,
        "min_growth": input.min_growth,
        "limit": input.limit
    }

    query = """
    MATCH (i:Investor)-[inv:INVESTED_IN]->(c:Company)
    WHERE inv.event_date >= $since_year
      AND inv.company_sector_at_investment IS NOT NULL

    // Group by sector and year
    WITH inv.company_sector_at_investment AS sector,
         inv.event_date AS year,
         count(*) AS investments
    ORDER BY sector, year

    // Collect timeline for each sector
    WITH sector,
         collect({year: year, count: investments}) AS timeline,
         sum(investments) AS total_investments

    // Calculate growth from baseline to latest
    WITH sector, timeline, total_investments,
         timeline[-1].count AS latest_year_count,
         timeline[0].count AS baseline_count,
         timeline[-1].year AS latest_year,
         timeline[0].year AS baseline_year
    WHERE baseline_count > 0
      AND latest_year_count > baseline_count

    WITH sector, total_investments, latest_year, baseline_year,
         latest_year_count, baseline_count,
         (latest_year_count - baseline_count) * 100.0 / baseline_count AS growth_pct
    WHERE growth_pct >= $min_growth

    RETURN sector,
           baseline_year,
           baseline_count,
           latest_year,
           latest_year_count,
           total_investments,
           round(growth_pct) AS growth_pct
    ORDER BY growth_pct DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No trending sectors found with at least {input.min_growth}% growth since {input.since_year}."

    sectors = []
    for r in results:
        sectors.append(
            f"**{r['sector']}**\\n"
            f"  Growth: {r['baseline_count']} ({r['baseline_year']}) -> {r['latest_year_count']} ({r['latest_year']}) = +{r['growth_pct']}%\\n"
            f"  Total investments: {r['total_investments']}"
        )

    return f"Trending sectors (since {input.since_year}, min {input.min_growth}% growth):\\n\\n" + "\\n\\n".join(sectors)


async def track_investor_evolution_impl(ctx: RunContext[dict], input: TrackInvestorEvolutionInput) -> str:
    """Track how an investor has evolved their sector focus over time."""
    neo4j = ctx.deps["neo4j"]

    params = {
        "investor": input.investor_name,
        "since_year": input.since_year
    }

    query = """
    MATCH (i:Investor)
    WHERE toLower(i.investor_name) CONTAINS toLower($investor)

    MATCH (i)-[inv:INVESTED_IN]->(c:Company)
    WHERE inv.event_date >= $since_year
      AND inv.company_sector_at_investment IS NOT NULL

    WITH i, inv.event_date AS year,
         collect(DISTINCT inv.company_sector_at_investment) AS sectors,
         count(*) AS investment_count
    ORDER BY year

    RETURN i.investor_name AS investor,
           i.investor_type AS type,
           collect({
             year: year,
             sectors: sectors,
             sector_count: size(sectors),
             investment_count: investment_count
           }) AS evolution
    LIMIT 1
    """

    results = await neo4j.run_query_async(query, params)

    if not results or not results[0]['investor']:
        return f"No investor found matching '{input.investor_name}' with activity since {input.since_year}."

    r = results[0]
    investor = r['investor']
    investor_type = r['type']
    evolution = r['evolution']

    if not evolution:
        return f"{investor} has no recorded investments since {input.since_year}."

    # Format evolution timeline
    timeline = [f"**{investor}** ({investor_type}) - Sector Evolution:\\n"]

    for period in evolution:
        year = period['year']
        sector_count = period['sector_count']
        investment_count = period['investment_count']
        sectors = period['sectors'][:5]  # Show first 5 sectors

        sectors_str = ", ".join(sectors[:3])
        if len(sectors) > 3:
            sectors_str += f" (+{len(sectors)-3} more)"

        timeline.append(
            f"{year}: {sector_count} sectors, {investment_count} investments\\n"
            f"  {sectors_str}"
        )

    # Add summary
    first_year = evolution[0]['year']
    last_year = evolution[-1]['year']
    first_sectors = evolution[0]['sector_count']
    last_sectors = evolution[-1]['sector_count']
    expansion = last_sectors - first_sectors

    timeline.append(
        f"\\nSummary ({first_year}-{last_year}):\\n"
        f"  Sector expansion: {first_sectors} -> {last_sectors} sectors ({'+' if expansion > 0 else ''}{expansion})\\n"
        f"  Diversification: {'Increased' if expansion > 0 else 'Stable' if expansion == 0 else 'Focused'}"
    )

    return "\\n".join(timeline)


async def find_hot_investment_windows_impl(ctx: RunContext[dict], input: FindHotInvestmentWindowsInput) -> str:
    """Identify time periods (years) with spikes in investment activity."""
    neo4j = ctx.deps["neo4j"]

    params = {
        "since_year": input.since_year,
        "limit": input.limit
    }

    # Build sector filter
    sector_filter = ""
    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'"
        sector_filter = "AND inv.company_sector_at_investment IN $sectors"
        params["sectors"] = matching_sectors

    query = f"""
    MATCH (i:Investor)-[inv:INVESTED_IN]->(c:Company)
    WHERE inv.event_date >= $since_year
      {sector_filter}

    WITH inv.event_date AS year,
         count(*) AS investments,
         count(DISTINCT i) AS unique_investors,
         count(DISTINCT c) AS unique_companies

    WITH year, investments, unique_investors, unique_companies,
         investments * 1.0 / unique_investors AS avg_per_investor

    RETURN year,
           investments,
           unique_investors,
           unique_companies,
           round(avg_per_investor * 10) / 10 AS avg_per_investor
    ORDER BY investments DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No investment data found{' for ' + input.sector if input.sector else ''} since {input.since_year}."

    windows = []
    for r in results:
        windows.append(
            f"**{r['year']}**: {r['investments']} investments\\n"
            f"  Investors: {r['unique_investors']}\\n"
            f"  Companies: {r['unique_companies']}\\n"
            f"  Avg per investor: {r['avg_per_investor']}"
        )

    title = f"Hot investment windows{' in ' + input.sector if input.sector else ''} (since {input.since_year}):"
    return f"{title}\\n\\n" + "\\n\\n".join(windows)


async def predict_next_investors_impl(ctx: RunContext[dict], input: PredictNextInvestorsInput) -> str:
    """Predict which investors are likely to invest next in a company."""
    neo4j = ctx.deps["neo4j"]

    params = {"company": input.company_name, "limit": input.limit}

    query = """
    // Find the company and its current investors
    MATCH (c:Company)
    WHERE toLower(c.company_name) CONTAINS toLower($company)

    MATCH (current:Investor)-[:INVESTED_IN]->(c)

    // Find syndicate partners of current investors who haven't invested yet
    MATCH (current)-[syn:CO_INVESTED_WITH]->(candidate:Investor)
    WHERE syn.is_syndicate = true
      AND NOT (candidate)-[:INVESTED_IN]->(c)

    // Calculate prediction score
    WITH c, candidate,
         count(DISTINCT current) AS shared_syndicate_partners,
         sum(syn.co_investment_count) AS total_syndicate_strength,
         collect(DISTINCT current.investor_name)[0..3] AS connecting_investors

    // Get candidate's early signal status for bonus points
    OPTIONAL MATCH (candidate)
    WHERE candidate.is_early_signal = true

    WITH c, candidate, shared_syndicate_partners, total_syndicate_strength,
         connecting_investors,
         CASE WHEN candidate.is_early_signal = true THEN 1.5 ELSE 1.0 END AS signal_multiplier

    // Calculate final prediction score
    WITH c, candidate, shared_syndicate_partners, total_syndicate_strength,
         connecting_investors, signal_multiplier,
         (shared_syndicate_partners * total_syndicate_strength * signal_multiplier) AS prediction_score

    RETURN c.company_name AS company,
           candidate.investor_name AS predicted_investor,
           candidate.investor_type AS investor_type,
           shared_syndicate_partners,
           total_syndicate_strength,
           round(prediction_score) AS confidence_score,
           connecting_investors,
           CASE WHEN candidate.is_early_signal = true THEN 'Yes' ELSE 'No' END AS early_signal
    ORDER BY prediction_score DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No company found matching '{input.company_name}' or insufficient syndicate data for predictions."

    company = results[0]['company']
    predictions = []

    for r in results:
        connectors = ", ".join(r['connecting_investors'][:2])
        predictions.append(
            f"**{r['predicted_investor']}** ({r['investor_type']})\\n"
            f"  Confidence score: {r['confidence_score']}\\n"
            f"  Syndicate partners: {r['shared_syndicate_partners']}\\n"
            f"  Connection strength: {r['total_syndicate_strength']}\\n"
            f"  Early signal investor: {r['early_signal']}\\n"
            f"  Via: {connectors}..."
        )

    return f"Predicted next investors for **{company}**:\\n\\n" + "\\n\\n".join(predictions)


async def recommend_partnerships_impl(ctx: RunContext[dict], input: RecommendPartnershipsInput) -> str:
    """Recommend companies for partnerships based on portfolio overlap."""
    neo4j = ctx.deps["neo4j"]

    params = {
        "company": input.company_name,
        "min_shared": input.min_shared_investors,
        "limit": input.limit
    }

    # Build sector filter if provided
    sector_filter = ""
    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'"
        sector_filter = """
        MATCH (partner)-[sec:IN_SECTOR]->(s:Sector)
        WHERE s.sector_name IN $sectors
          AND (sec.valid_to = "" OR sec.valid_to IS NULL)
        """
        params["sectors"] = matching_sectors

    query = f"""
    // Find the company and its portfolio peers
    MATCH (c:Company)
    WHERE toLower(c.company_name) CONTAINS toLower($company)

    MATCH (c)-[r:PORTFOLIO_PEERS]-(partner:Company)
    WHERE r.shared_investor_count >= $min_shared

    {sector_filter}

    // Get additional context
    WITH c, partner, r.shared_investor_count AS shared_investors,
         r.peer_strength AS peer_strength

    // Check if partner is a network bridge (quality indicator)
    OPTIONAL MATCH (partner)
    WHERE partner.is_network_bridge = true

    WITH c, partner, shared_investors, peer_strength,
         CASE WHEN partner.is_network_bridge = true THEN 1.3 ELSE 1.0 END AS quality_multiplier

    // Calculate partnership match score
    WITH c, partner, shared_investors, peer_strength, quality_multiplier,
         (shared_investors * quality_multiplier) AS match_score

    // Get sample shared investors
    MATCH (shared_inv:Investor)-[:INVESTED_IN]->(c)
    MATCH (shared_inv)-[:INVESTED_IN]->(partner)

    WITH c, partner, shared_investors, peer_strength, match_score,
         collect(DISTINCT shared_inv.investor_name)[0..5] AS sample_shared_investors

    RETURN c.company_name AS company,
           partner.company_name AS recommended_partner,
           partner.founded_year AS founded,
           shared_investors,
           peer_strength,
           round(match_score) AS match_score,
           sample_shared_investors,
           CASE WHEN partner.is_network_bridge = true THEN 'Yes' ELSE 'No' END AS high_quality
    ORDER BY match_score DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No company found matching '{input.company_name}' or insufficient portfolio peer data."

    company = results[0]['company']
    recommendations = []

    for r in results:
        founded_str = f" (founded {r['founded']})" if r['founded'] else ""
        shared_invs = ", ".join(r['sample_shared_investors'][:3])
        if len(r['sample_shared_investors']) > 3:
            shared_invs += "..."

        recommendations.append(
            f"**{r['recommended_partner']}**{founded_str}\\n"
            f"  Match score: {r['match_score']}\\n"
            f"  Shared investors: {r['shared_investors']}\\n"
            f"  Peer strength: {r['peer_strength']}\\n"
            f"  High quality: {r['high_quality']}\\n"
            f"  Common backers: {shared_invs}"
        )

    title = f"Recommended partnerships for **{company}**"
    if input.sector:
        title += f" in {input.sector}"

    return f"{title}:\\n\\n" + "\\n\\n".join(recommendations)


async def optimize_warm_intro_path_impl(ctx: RunContext[dict], input: OptimizeWarmIntroPathInput) -> str:
    """Find optimal warm introduction paths to an investor using super connectors."""
    neo4j = ctx.deps["neo4j"]

    params = {"investor": input.target_investor, "limit": input.limit}

    # Build sector filter for super connectors
    sector_filter = ""
    if input.sector:
        matching_sectors = await find_matching_sectors_async(neo4j, input.sector)
        if not matching_sectors:
            return f"No sectors found matching '{input.sector}'"
        sector_filter = """
        MATCH (connector)-[:WORKS_AT]->(sector_inv:Investor)-[:INVESTED_IN]->(sector_co:Company)
        WHERE ANY(s IN $sectors WHERE toLower(sector_co.company_sector_at_investment) CONTAINS toLower(s))
        WITH DISTINCT connector
        """
        params["sectors"] = matching_sectors

    query = f"""
    // Find target investor
    MATCH (target:Investor)
    WHERE toLower(target.investor_name) CONTAINS toLower($investor)

    // Path 1: Via super connectors (people who worked at multiple firms)
    {sector_filter}
    MATCH (connector:Person)-[:WORKS_AT]->(target)
    WHERE connector.is_super_connector = true

    MATCH (connector)-[:WORKS_AT]->(other_inv:Investor)
    WHERE other_inv <> target

    WITH target, connector, other_inv,
         connector.investor_connection_count AS connections,
         connector.connector_strength AS strength

    // Calculate path quality score
    WITH target, connector, other_inv, connections, strength,
         CASE strength
           WHEN 'very_high' THEN 4
           WHEN 'high' THEN 3
           WHEN 'medium' THEN 2
           ELSE 1
         END AS quality_score

    RETURN target.investor_name AS target_investor,
           'Super Connector' AS path_type,
           connector.name AS connector_name,
           other_inv.investor_name AS connecting_firm,
           connections AS total_connections,
           strength,
           quality_score,
           'Person worked at both ' + other_inv.investor_name + ' and ' + target.investor_name AS path_description
    ORDER BY quality_score DESC, connections DESC
    LIMIT $limit

    UNION

    // Path 2: Via Company Team (PRIMARY path - portfolio companies)
    MATCH (target:Investor)
    WHERE toLower(target.investor_name) CONTAINS toLower($investor)

    // Find portfolio companies
    MATCH (target)-[:INVESTED_IN]->(portfolio:Company)

    // Find people at those companies (your connectors)
    MATCH (connector:Person)-[:WORKS_AT]->(portfolio)

    WITH target, connector, portfolio,
         CASE WHEN connector.is_super_connector = true THEN 4 ELSE 3 END AS quality_score

    RETURN target.investor_name AS target_investor,
           'Company Team' AS path_type,
           connector.name AS connector_name,
           portfolio.company_name AS connecting_firm,
           1 AS total_connections,
           'medium' AS strength,
           quality_score,
           'Team at ' + portfolio.company_name + ' (funded by ' + target.investor_name + ')' AS path_description
    ORDER BY quality_score DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, params)

    if not results:
        return f"No warm intro paths found to '{input.target_investor}'."

    target = results[0]['target_investor']
    paths = []

    for r in results:
        paths.append(
            f"**{r['path_type']} Path**\\n"
            f"  Connector: {r['connector_name']}\\n"
            f"  Via: {r['connecting_firm']}\\n"
            f"  Strength: {r['strength'].upper()}\\n"
            f"  Path: {r['path_description']}"
        )

    return f"Warm intro paths to **{target}**:\\n\\n" + "\\n\\n".join(paths)


async def recommend_investors_for_company_impl(ctx: RunContext[dict], input: RecommendInvestorsForCompanyInput) -> str:
    """Recommend investors for a company by sector/stage/location."""
    neo4j = ctx.deps["neo4j"]

    # This is the same as search_investors_by_sector with different naming
    query = """
    MATCH (i:Investor)
    WHERE $sector IN i.sectors
      AND i.recency_score > 0.3
    RETURN i.investor_name AS name,
           i.investor_type AS type,
           i.portfolio_size AS portfolio_size,
           i.stage_preferences AS stages,
           i.recency_score AS recency
    ORDER BY i.recency_score DESC, i.portfolio_size DESC
    LIMIT $limit
    """

    results = await neo4j.run_query_async(query, {
        "sector": input.sector,
        "limit": input.limit
    })

    if not results:
        return f"No investors found for {input.sector}."

    investors = []
    for r in results:
        activity = "Very Active" if r['recency'] >= 0.8 else "Active"
        investors.append(f"**{r['name']}** ({r['type']})\\n  Portfolio: {r['portfolio_size']} | Activity: {activity}")

    return f"Recommended Investors for {input.sector}:\\n\\n" + "\\n".join(investors)


async def search_grant_programs_impl(ctx: RunContext[dict], input: SearchGrantProgramsInput) -> str:
    """Search for government grant programs."""
    # Simplified - would query GrantProgram nodes in real implementation
    return "Grant programs: BIRAC (biotech), DST NIDHI (deep tech), MEITY (IT), Atal Innovation Mission (all sectors). Contact government websites for applications."
