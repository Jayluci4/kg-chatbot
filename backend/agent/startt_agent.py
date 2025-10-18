"""
Pydantic AI Agent for Startt Investor Network
Configured with Azure OpenAI GPT-5 and 3 starter tools
"""

import os
from pydantic_ai import Agent
from dotenv import load_dotenv

from agent.system_prompt import SYSTEM_PROMPT
from agent.tools.search_tools import (
    SearchPersonInput,
    SearchInvestorsInput,
    WarmIntroInput,
    SearchInvestorsByStageInput,
    FindCompanyInvestorsInput,
    AnalyzeInvestorActivityInput,
    FindCoInvestorsInput,
    SearchCompaniesBySectorInput,
    GetInvestmentTrendsInput,
    search_person_impl,
    search_investors_by_sector_impl,
    find_warm_intro_to_investor_impl,
    search_investors_by_stage_impl,
    find_company_investors_impl,
    analyze_investor_activity_impl,
    find_co_investors_impl,
    search_companies_by_sector_impl,
    get_investment_trends_impl,
)

from agent.tools.people_tools import (
    GetPersonProfileInput,
    FindPeopleAtCompanyInput,
    FindPeopleAtInvestorInput,
    get_person_profile_impl,
    find_people_at_company_impl,
    find_people_at_investor_impl,
)

from agent.tools.latent_tools import (
    FindInvestorSyndicatesInput,
    FindEarlySignalInvestorsInput,
    FindPortfolioPeersInput,
    FindBridgeCompaniesInput,
    FindCrossSectorInvestorsInput,
    FindSuperConnectorsInput,
    FindInvestorAlumniCompaniesInput,
    FindGeographicFlowsInput,
    FindEmergingSyndicatesInput,
    FindTrendingSectorsInput,
    TrackInvestorEvolutionInput,
    FindHotInvestmentWindowsInput,
    PredictNextInvestorsInput,
    RecommendPartnershipsInput,
    OptimizeWarmIntroPathInput,
    RecommendInvestorsForCompanyInput,
    SearchGrantProgramsInput,
    find_investor_syndicates_impl,
    find_early_signal_investors_impl,
    find_portfolio_peers_impl,
    find_bridge_companies_impl,
    find_cross_sector_investors_impl,
    find_super_connectors_impl,
    find_investor_alumni_companies_impl,
    find_geographic_flows_impl,
    find_emerging_syndicates_impl,
    find_trending_sectors_impl,
    track_investor_evolution_impl,
    find_hot_investment_windows_impl,
    predict_next_investors_impl,
    recommend_partnerships_impl,
    optimize_warm_intro_path_impl,
    recommend_investors_for_company_impl,
    search_grant_programs_impl,
)

load_dotenv()

# Configure OpenAI GPT-4o-mini
# Pydantic AI will use OPENAI_API_KEY from environment
model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Create agent with dependencies
agent = Agent(
    model=model_name,
    deps_type=dict,  # Will pass {"neo4j": Neo4jConnection}
    system_prompt=SYSTEM_PROMPT,
)


@agent.tool
async def search_person(ctx, input: SearchPersonInput) -> str:
    """
    Search for people by name in the startup ecosystem.

    Use this tool to find founders, investors, or executives by name.
    Returns LinkedIn profiles, affiliations, and investor status.

    Args:
        name: Person's name to search for (can be partial)
        limit: Maximum number of results (default 10)

    Examples:
        - "who is kunal shah?"
        - "find rahul jain"
        - "search for naval ravikant"
    """
    return await search_person_impl(ctx, input)


@agent.tool
async def search_investors_by_sector(ctx, input: SearchInvestorsInput) -> str:
    """
    Find investors who invest in a specific sector.

    Use this tool to discover VCs, angels, and corporate investors
    by sector, stage, and location filters.

    Args:
        sector: Sector to search (e.g., FinTech, EdTech, HealthTech)
        stage: Optional investment stage (Seed, Series A, etc.)
        metro: Optional location (Bengaluru Metro, Mumbai Metro, etc.)
        limit: Maximum results (default 20)

    Examples:
        - "find FinTech investors in Bengaluru"
        - "who invests in EdTech at Seed stage?"
        - "show me AI/ML investors"
    """
    return await search_investors_by_sector_impl(ctx, input)


@agent.tool
async def find_warm_intro_to_investor(ctx, input: WarmIntroInput) -> str:
    """
    Find warm introduction paths to an investor through mutual connections.

    Use this tool when user wants to get introduced to a specific investor
    or VC firm. Finds super connectors who can make the introduction.

    Args:
        investor_name: Name of investor or VC firm

    Trigger words: "intro", "introduction", "reach", "connect", "meet"

    Examples:
        - "how can i get an intro to kunal shah?"
        - "introduce me to accel partners"
        - "how do i reach sequoia capital?"
    """
    return await find_warm_intro_to_investor_impl(ctx, input)


# =============================================================================
# BATCH 1: DISCOVERY & SEARCH TOOLS (6 additional tools)
# =============================================================================


@agent.tool
async def search_investors_by_stage(ctx, input: SearchInvestorsByStageInput) -> str:
    """
    Find investors who invest in a specific funding stage.

    Use this tool to find VCs and angels who focus on particular stages.

    Args:
        stage: Funding stage (e.g., "Seed", "Series A", "Pre-seed", "Series B")
        sector: Optional sector filter (e.g., "EdTech", "FinTech")
        limit: Maximum number of results (default 10)

    Examples:
        - "find Seed investors"
        - "who invests in Series A?"
        - "show me Pre-seed investors in FinTech"
    """
    return await search_investors_by_stage_impl(ctx, input)


@agent.tool
async def find_company_investors(ctx, input: FindCompanyInvestorsInput) -> str:
    """
    Find all investors who invested in a specific company.

    Use this tool when user asks about a company's investor list.

    Args:
        company_name: Name of the company

    Examples:
        - "who invested in Razorpay?"
        - "show me investors in Ola"
        - "who funded Flipkart?"
    """
    return await find_company_investors_impl(ctx, input)


@agent.tool
async def analyze_investor_activity(ctx, input: AnalyzeInvestorActivityInput) -> str:
    """
    Get detailed analysis of an investor's activity and portfolio.

    Use this tool to analyze an investor's investment history, sectors, and portfolio.

    Args:
        investor_name: Name of the investor

    Examples:
        - "tell me about Sequoia"
        - "what does Accel invest in?"
        - "analyze Matrix Partners portfolio"
    """
    return await analyze_investor_activity_impl(ctx, input)


@agent.tool
async def find_co_investors(ctx, input: FindCoInvestorsInput) -> str:
    """
    Find investors who frequently co-invest with a given investor.

    Use this tool to discover syndicate partners and co-investment patterns.

    Args:
        investor_name: Name of the investor
        min_co_investments: Minimum number of co-investments (default 3)

    Examples:
        - "who invests alongside Sequoia?"
        - "find co-investors of Accel"
        - "who co-invests with Blume Ventures?"
    """
    return await find_co_investors_impl(ctx, input)


@agent.tool
async def search_companies_by_sector(ctx, input: SearchCompaniesBySectorInput) -> str:
    """
    Search for companies in a specific sector.

    Use this tool to discover startups and companies by sector.

    Args:
        sector: Sector name (e.g., "EdTech", "FinTech", "HealthTech")
        limit: Maximum number of results (default 10)

    Examples:
        - "show me EdTech companies"
        - "list FinTech startups"
        - "find AI/ML companies"
    """
    return await search_companies_by_sector_impl(ctx, input)


@agent.tool
async def get_investment_trends(ctx, input: GetInvestmentTrendsInput) -> str:
    """
    Analyze investment trends over time, showing year-by-year investment counts.

    Use this tool for temporal analysis of investment activity.

    Args:
        sector: Optional sector to filter by (e.g., "EdTech", "FinTech")
        start_year: Start year for analysis (default 2020)

    Examples:
        - "show investment trends in EdTech since 2021"
        - "how active was 2023?"
        - "investment trends in FinTech"
    """
    return await get_investment_trends_impl(ctx, input)


# =============================================================================
# BATCH 2: PEOPLE SEARCH TOOLS (3 tools)
# =============================================================================


@agent.tool
async def get_person_profile(ctx, input: GetPersonProfileInput) -> str:
    """Get detailed profile of a person including work history."""
    return await get_person_profile_impl(ctx, input)


@agent.tool
async def find_people_at_company(ctx, input: FindPeopleAtCompanyInput) -> str:
    """Find people who work or worked at a company."""
    return await find_people_at_company_impl(ctx, input)


@agent.tool
async def find_people_at_investor(ctx, input: FindPeopleAtInvestorInput) -> str:
    """Find people who work or worked at an investor firm."""
    return await find_people_at_investor_impl(ctx, input)


# =============================================================================
# BATCH 3+: LATENT RELATIONSHIPS & ADVANCED TOOLS (17 tools)
# =============================================================================


@agent.tool
async def find_investor_syndicates(ctx, input: FindInvestorSyndicatesInput) -> str:
    """Find investor syndicates (frequent co-investors)."""
    return await find_investor_syndicates_impl(ctx, input)


@agent.tool
async def find_early_signal_investors(ctx, input: FindEarlySignalInvestorsInput) -> str:
    """Find early signal investors who invest in successful companies early."""
    return await find_early_signal_investors_impl(ctx, input)


@agent.tool
async def find_portfolio_peers(ctx, input: FindPortfolioPeersInput) -> str:
    """Find portfolio peer companies with shared investors."""
    return await find_portfolio_peers_impl(ctx, input)


@agent.tool
async def find_bridge_companies(ctx, input: FindBridgeCompaniesInput) -> str:
    """Find bridge companies connecting multiple investor networks."""
    return await find_bridge_companies_impl(ctx, input)


@agent.tool
async def find_cross_sector_investors(ctx, input: FindCrossSectorInvestorsInput) -> str:
    """Find investors who invest across multiple sectors."""
    return await find_cross_sector_investors_impl(ctx, input)


@agent.tool
async def find_super_connectors(ctx, input: FindSuperConnectorsInput) -> str:
    """Find super connectors - people connecting multiple investors."""
    return await find_super_connectors_impl(ctx, input)


@agent.tool
async def find_investor_alumni_companies(ctx, input: FindInvestorAlumniCompaniesInput) -> str:
    """Find companies that produce investors."""
    return await find_investor_alumni_companies_impl(ctx, input)


@agent.tool
async def find_geographic_flows(ctx, input: FindGeographicFlowsInput) -> str:
    """Find geographic investment flows between metros."""
    return await find_geographic_flows_impl(ctx, input)


@agent.tool
async def find_emerging_syndicates(ctx, input: FindEmergingSyndicatesInput) -> str:
    """Find emerging syndicates with high recent activity."""
    return await find_emerging_syndicates_impl(ctx, input)


@agent.tool
async def find_trending_sectors(ctx, input: FindTrendingSectorsInput) -> str:
    """Find sectors with high growth rates."""
    return await find_trending_sectors_impl(ctx, input)


@agent.tool
async def track_investor_evolution(ctx, input: TrackInvestorEvolutionInput) -> str:
    """Track how an investor's focus has evolved over time."""
    return await track_investor_evolution_impl(ctx, input)


@agent.tool
async def find_hot_investment_windows(ctx, input: FindHotInvestmentWindowsInput) -> str:
    """Find time windows with high investment activity."""
    return await find_hot_investment_windows_impl(ctx, input)


@agent.tool
async def predict_next_investors(ctx, input: PredictNextInvestorsInput) -> str:
    """Predict next likely investors based on syndicate patterns."""
    return await predict_next_investors_impl(ctx, input)


@agent.tool
async def recommend_partnerships(ctx, input: RecommendPartnershipsInput) -> str:
    """Recommend strategic partnerships based on portfolio overlap."""
    return await recommend_partnerships_impl(ctx, input)


@agent.tool
async def optimize_warm_intro_path(ctx, input: OptimizeWarmIntroPathInput) -> str:
    """Optimize warm intro paths using super connectors."""
    return await optimize_warm_intro_path_impl(ctx, input)


@agent.tool
async def recommend_investors_for_company(ctx, input: RecommendInvestorsForCompanyInput) -> str:
    """Recommend investors for a company by sector/stage/location."""
    return await recommend_investors_for_company_impl(ctx, input)


@agent.tool
async def search_grant_programs(ctx, input: SearchGrantProgramsInput) -> str:
    """Search for government grant programs (non-dilutive funding)."""
    return await search_grant_programs_impl(ctx, input)


async def run_agent(message: str, neo4j_connection) -> dict:
    """
    Run the agent with a user message.

    Args:
        message: User's chat message
        neo4j_connection: Neo4jConnection instance

    Returns:
        dict with 'content' and 'tools_called' keys
    """
    deps = {"neo4j": neo4j_connection}

    try:
        result = await agent.run(message, deps=deps)

        # Extract tool calls from result messages
        tools_called = []
        all_messages = result.all_messages()

        # Build a map of tool calls to their outputs
        # Tool returns appear AFTER tool calls in the message list
        tool_outputs_by_name = []

        for i, msg in enumerate(all_messages):
            # Check for tool calls in message parts
            if hasattr(msg, 'parts'):
                for part in msg.parts:
                    part_type = type(part).__name__

                    # ToolCallPart: has tool_name + args (but NOT content)
                    if part_type == 'ToolCallPart' and hasattr(part, 'tool_name'):
                        # Get tool args - could be dict or need parsing
                        tool_args = {}
                        if hasattr(part, 'args'):
                            if isinstance(part.args, dict):
                                tool_args = part.args
                            elif isinstance(part.args, str):
                                import json
                                try:
                                    tool_args = json.loads(part.args)
                                except:
                                    tool_args = {"raw": part.args}

                        tools_called.append({
                            "tool_name": part.tool_name,
                            "tool_input": tool_args,
                            "tool_output": None,  # Will be filled later
                        })

                    # ToolReturnPart: has tool_name + content
                    elif part_type == 'ToolReturnPart' and hasattr(part, 'content'):
                        # Store tool outputs in order they appear
                        tool_outputs_by_name.append(part.content)

        # Match tool outputs to tool calls (in order)
        for i, tool in enumerate(tools_called):
            if i < len(tool_outputs_by_name):
                tool['tool_output'] = tool_outputs_by_name[i]

        # Get the final response content
        # In Pydantic AI 1.1.0, result.output contains the final output
        content = str(result.output) if result.output else str(result)

        return {
            "content": content,
            "tools_called": tools_called,
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise Exception(f"Agent execution failed: {str(e)}") from e


# Export for use in FastAPI
__all__ = ["agent", "run_agent"]
