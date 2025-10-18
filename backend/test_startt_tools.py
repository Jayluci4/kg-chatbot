"""
Test Startt agent tools with minimal system prompt
"""
import asyncio
import sys
sys.path.insert(0, '.')

from pydantic_ai import Agent
import os
from dotenv import load_dotenv

from agent.tools.search_tools import (
    SearchPersonInput,
    search_person_impl,
)
from db.neo4j import get_neo4j

load_dotenv()

# Configure Azure OpenAI
os.environ["AZURE_OPENAI_API_KEY"] = os.getenv("AZURE_GPT5_KEY", "")
os.environ["AZURE_OPENAI_ENDPOINT"] = os.getenv("AZURE_ENDPOINT", "")
os.environ["OPENAI_API_VERSION"] = os.getenv("AZURE_API_VERSION", "2024-12-01-preview")

azure_model = f"azure:{os.getenv('AZURE_DEPLOYMENT', 'gpt-5-chat')}"

# Create agent with SIMPLE system prompt
simple_prompt = """You are a helpful assistant for the Indian startup ecosystem.

When users ask about people, use the search_person tool to find them in the database."""

agent = Agent(
    model=azure_model,
    deps_type=dict,
    system_prompt=simple_prompt,
)

@agent.tool
async def search_person(ctx, input: SearchPersonInput) -> str:
    """
    Search for people by name in the startup ecosystem.
    Use this when the user asks "who is X" or "find X".
    """
    print(f"[OK] TOOL CALLED: search_person(name='{input.name}')")
    return await search_person_impl(ctx, input)

async def test():
    neo4j = get_neo4j()
    deps = {"neo4j": neo4j}

    print("[OK] Testing with SIMPLE system prompt...")
    print("=" * 80)

    message = "who is kunal shah?"
    result = await agent.run(message, deps=deps)

    print(f"\n[RESULT] {result.output[:200]}...")

    # Check for tool calls
    tool_called = False
    for msg in result.all_messages():
        if hasattr(msg, 'parts'):
            for part in msg.parts:
                if hasattr(part, 'tool_name'):
                    print(f"\n[OK] TOOL CALLED: {part.tool_name}")
                    tool_called = True

    if not tool_called:
        print("\n[ERROR] NO TOOL CALLED!")
    else:
        print("\n[SUCCESS] Tool calling works with Startt tools!")

    neo4j.close()

if __name__ == "__main__":
    asyncio.run(test())
