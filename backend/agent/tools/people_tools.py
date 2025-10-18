"""
People search tools for Pydantic AI agent
Tools for finding and profiling people in the startup ecosystem
"""

from pydantic import BaseModel, Field
from typing import Optional
from pydantic_ai import RunContext
from .search_tools import sanitize_fulltext_query


class GetPersonProfileInput(BaseModel):
    """Input for get_person_profile tool"""
    identifier: str = Field(..., description="LinkedIn URL or exact person name")


class FindPeopleAtCompanyInput(BaseModel):
    """Input for find_people_at_company tool"""
    company_name: str = Field(..., description="Name of the company")
    role_filter: Optional[str] = Field(None, description="Optional role filter (e.g., 'Founder', 'CEO')")
    limit: int = Field(20, description="Maximum number of people to return")


class FindPeopleAtInvestorInput(BaseModel):
    """Input for find_people_at_investor tool"""
    investor_name: str = Field(..., description="Name of the investor firm")
    role_filter: Optional[str] = Field(None, description="Optional role filter (e.g., 'Partner', 'Analyst')")
    limit: int = Field(20, description="Maximum number of people to return")


async def get_person_profile_impl(ctx: RunContext[dict], input: GetPersonProfileInput) -> str:
    """
    Get detailed profile of a person including full work history.
    Also checks if person is an angel/VC investor.
    """
    neo4j = ctx.deps["neo4j"]

    # Determine if identifier is LinkedIn URL or name
    is_linkedin = 'linkedin.com' in input.identifier.lower() or input.identifier.startswith('in/')

    if is_linkedin:
        # Clean LinkedIn URL
        identifier = input.identifier.lower().replace('https://', '').replace('http://', '').replace('www.', '')
        if not identifier.startswith('linkedin.com/in/'):
            identifier = 'linkedin.com/in/' + identifier.split('/')[-1]

        query = """
        MATCH (p:Person {linkedin: $identifier})
        RETURN p
        LIMIT 1
        """
    else:
        query = """
        MATCH (p:Person)
        WHERE toLower(p.name) = toLower($identifier)
        RETURN p
        LIMIT 1
        """

    result = await neo4j.run_query_async(query, {"identifier": input.identifier if not is_linkedin else identifier})

    if not result:
        if is_linkedin:
            return f"No profile found for LinkedIn: {input.identifier}\\n\\nTry:\\n- Using search_person() to find the correct LinkedIn URL\\n- Checking if the URL format is correct"
        else:
            return f"No profile found for name: {input.identifier}\\n\\nTry:\\n- Using search_person() to find exact name\\n- Using LinkedIn URL instead"

    person = result[0]['p']

    # Get full work history
    history_query = """
    MATCH (p:Person {linkedin: $linkedin})-[r:WORKS_AT]->(org)
    RETURN org.company_name AS company,
           org.investor_name AS investor,
           r.role AS role,
           r.role_category AS role_category,
           r.valid_from AS valid_from,
           r.valid_to AS valid_to
    ORDER BY r.valid_to DESC, r.valid_from DESC
    """

    work_history = await neo4j.run_query_async(history_query, {"linkedin": person['linkedin']})

    # Format work history
    current_roles = []
    past_roles = []

    for work in work_history:
        org_name = work['company'] or work['investor']
        if not org_name:
            continue

        org_type = 'Company' if work['company'] else 'Investor'
        role = work['role_category'] or work['role'] or 'Team Member'

        is_current = not work['valid_to'] or work['valid_to'] == ''

        role_entry = f"{role} at {org_name} ({org_type})"

        if is_current:
            current_roles.append(role_entry)
        else:
            past_roles.append(role_entry)

    # Build profile
    profile_parts = [
        f"=== Profile: {person['name']} ===",
        f"LinkedIn: {person['linkedin']}",
        ""
    ]

    # Add super connector info
    if person.get('cross_entity'):
        profile_parts.append("[Multi-company experience]\\n")

    # Add current roles
    if current_roles:
        profile_parts.append("CURRENT ROLES:")
        for role in current_roles:
            profile_parts.append(f"  - {role}")
        profile_parts.append("")

    # Add past roles
    if past_roles:
        profile_parts.append(f"PAST EXPERIENCE ({len(past_roles)} roles):")
        for role in past_roles[:10]:
            profile_parts.append(f"  - {role}")
        if len(past_roles) > 10:
            profile_parts.append(f"  [... and {len(past_roles)-10} more past roles]")
        profile_parts.append("")

    # Add stats
    profile_parts.append("STATISTICS:")
    profile_parts.append(f"  Total affiliations: {len(work_history)}")
    profile_parts.append(f"  Current roles: {len(current_roles)}")
    profile_parts.append(f"  Past roles: {len(past_roles)}")

    # Check if person is also an investor
    investor_query = """
    MATCH (inv:Investor)
    WHERE toLower(inv.investor_name) = toLower($person_name)
    RETURN inv.investor_name AS investor_name,
           inv.investor_type AS investor_type
    LIMIT 1
    """
    investor_result = await neo4j.run_query_async(investor_query, {"person_name": person['name']})

    if investor_result:
        inv = investor_result[0]
        profile_parts.append("")
        profile_parts.append("="*60)
        profile_parts.append(f"[INVESTOR PROFILE DETECTED]")
        profile_parts.append(f"This person is also: {inv['investor_name']} ({inv['investor_type']})")
        profile_parts.append("="*60)
        profile_parts.append("")
        profile_parts.append("[TIP] Use analyze_investor_activity() for complete portfolio breakdown")

    return '\\n'.join(profile_parts)


async def find_people_at_company_impl(ctx: RunContext[dict], input: FindPeopleAtCompanyInput) -> str:
    """
    Find all people who work or worked at a specific company.
    """
    neo4j = ctx.deps["neo4j"]

    # Sanitize and search for company
    sanitized = sanitize_fulltext_query(input.company_name)
    companies = await neo4j.search_fulltext_async('company_name_ft', sanitized, limit=5)

    if not companies:
        return f"Company '{input.company_name}' not found.\\n\\nTry:\\n- Checking spelling\\n- Using partial name\\n- Using search_companies_by_sector() to find similar companies"

    company = companies[0]
    company_id = company['node'].element_id

    # Get people at this company
    query = """
    MATCH (c:Company)
    WHERE elementId(c) = $company_id
    MATCH (p:Person)-[r:WORKS_AT]->(c)
    """

    if input.role_filter:
        query += """
        WHERE toLower(r.role) CONTAINS toLower($role_filter)
           OR toLower(r.role_category) CONTAINS toLower($role_filter)
        """

    query += """
    WITH p, r,
         CASE WHEN r.valid_to = "" OR r.valid_to IS NULL THEN 1 ELSE 0 END AS is_current
    ORDER BY is_current DESC, r.role_category, r.role
    LIMIT $limit
    RETURN p.name AS name,
           p.linkedin AS linkedin,
           r.role AS role,
           r.role_category AS role_category,
           is_current
    """

    params = {"company_id": company_id, "limit": input.limit}
    if input.role_filter:
        params["role_filter"] = input.role_filter

    results = await neo4j.run_query_async(query, params)

    if not results:
        role_msg = f" with role '{input.role_filter}'" if input.role_filter else ""
        return f"No people found at {company['node']['company_name']}{role_msg}.\\n\\nTry:\\n- Removing role filter\\n- Using broader search terms"

    # Group by current vs past
    current_people = []
    past_people = []

    for person in results:
        role = person['role_category'] or person['role'] or 'Team Member'
        linkedin = person['linkedin'] or "N/A"

        entry = f"{person['name']} - {role}\\n      LinkedIn: {linkedin}"

        if person['is_current']:
            current_people.append(entry)
        else:
            past_people.append(entry)

    # Format output
    output_parts = [f"=== People at {company['node']['company_name']} ===", ""]

    if current_people:
        output_parts.append(f"CURRENT TEAM ({len(current_people)}):")
        for person in current_people:
            output_parts.append(f"  - {person}")
        output_parts.append("")

    if past_people:
        output_parts.append(f"ALUMNI ({len(past_people)}):")
        for person in past_people[:10]:
            output_parts.append(f"  - {person}")
        if len(past_people) > 10:
            output_parts.append(f"  [... and {len(past_people)-10} more alumni]")
        output_parts.append("")

    output_parts.append(f"Total people found: {len(results)}")
    if input.role_filter:
        output_parts.append(f"Filtered by role: {input.role_filter}")

    return '\\n'.join(output_parts)


async def find_people_at_investor_impl(ctx: RunContext[dict], input: FindPeopleAtInvestorInput) -> str:
    """
    Find all people who work or worked at a specific investor firm.
    """
    neo4j = ctx.deps["neo4j"]

    # Sanitize and search for investor
    sanitized = sanitize_fulltext_query(input.investor_name)
    investors = await neo4j.search_fulltext_async('investor_name_ft', sanitized, limit=5)

    if not investors:
        return f"Investor '{input.investor_name}' not found.\\n\\nTry:\\n- Checking spelling\\n- Using partial name\\n- Using search_investors_by_sector() to find similar investors"

    investor = investors[0]
    investor_id = investor['node'].element_id

    # Get people at this investor
    query = """
    MATCH (i:Investor)
    WHERE elementId(i) = $investor_id
    MATCH (p:Person)-[r:WORKS_AT]->(i)
    """

    if input.role_filter:
        query += """
        WHERE toLower(r.role) CONTAINS toLower($role_filter)
           OR toLower(r.role_category) CONTAINS toLower($role_filter)
        """

    query += """
    WITH p, r,
         CASE WHEN r.valid_to = "" OR r.valid_to IS NULL THEN 1 ELSE 0 END AS is_current
    ORDER BY is_current DESC, r.role_category, r.role
    LIMIT $limit
    RETURN p.name AS name,
           p.linkedin AS linkedin,
           r.role AS role,
           r.role_category AS role_category,
           is_current
    """

    params = {"investor_id": investor_id, "limit": input.limit}
    if input.role_filter:
        params["role_filter"] = input.role_filter

    results = await neo4j.run_query_async(query, params)

    if not results:
        role_msg = f" with role '{input.role_filter}'" if input.role_filter else ""
        return f"No people found at {investor['node']['investor_name']}{role_msg}.\\n\\nTry:\\n- Removing role filter\\n- Using broader search terms"

    # Group by current vs past
    current_people = []
    past_people = []

    for person in results:
        role = person['role_category'] or person['role'] or 'Team Member'
        linkedin = person['linkedin'] or "N/A"

        entry = f"{person['name']} - {role}\\n      LinkedIn: {linkedin}"

        if person['is_current']:
            current_people.append(entry)
        else:
            past_people.append(entry)

    # Format output
    output_parts = [f"=== People at {investor['node']['investor_name']} ===", ""]

    if current_people:
        output_parts.append(f"CURRENT TEAM ({len(current_people)}):")
        for person in current_people:
            output_parts.append(f"  - {person}")
        output_parts.append("")

    if past_people:
        output_parts.append(f"ALUMNI ({len(past_people)}):")
        for person in past_people[:10]:
            output_parts.append(f"  - {person}")
        if len(past_people) > 10:
            output_parts.append(f"  [... and {len(past_people)-10} more alumni]")
        output_parts.append("")

    output_parts.append(f"Total people found: {len(results)}")
    if input.role_filter:
        output_parts.append(f"Filtered by role: {input.role_filter}")

    return '\\n'.join(output_parts)
