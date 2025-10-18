"""
Test to verify tool calling mechanism in Pydantic AI
"""
import asyncio
import os
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from dotenv import load_dotenv

load_dotenv()

# Configure Azure OpenAI
os.environ["AZURE_OPENAI_API_KEY"] = os.getenv("AZURE_GPT5_KEY", "")
os.environ["AZURE_OPENAI_ENDPOINT"] = os.getenv("AZURE_ENDPOINT", "")
os.environ["OPENAI_API_VERSION"] = os.getenv("AZURE_API_VERSION", "2024-12-01-preview")

azure_model = f"azure:{os.getenv('AZURE_DEPLOYMENT', 'gpt-5-chat')}"

# Simple test agent
agent = Agent(
    model=azure_model,
    system_prompt="You are a helpful assistant. When users ask you to search for something, use the search tool.",
)

class SearchInput(BaseModel):
    query: str = Field(..., description="Search query")

@agent.tool
async def search(ctx, input: SearchInput) -> str:
    """Search for information. Use this tool when the user asks to search for something."""
    print(f"[OK] TOOL CALLED: search(query='{input.query}')")
    return f"Search results for: {input.query}"

async def test():
    print("[OK] Testing tool calling...")
    print(f"Agent model: {azure_model}")
    print(f"Agent tools: {agent._function_toolset}")
    print("=" * 80)

    result = await agent.run("search for python")

    print("\n[RESULT]")
    print(f"Output: {result.output}")
    print(f"\nMessages: {len(result.all_messages())}")

    tool_called = False
    for i, msg in enumerate(result.all_messages()):
        print(f"\nMessage {i}: {type(msg).__name__}")
        if hasattr(msg, 'parts'):
            for j, part in enumerate(msg.parts):
                print(f"  Part {j}: {type(part).__name__}")
                if hasattr(part, 'tool_name'):
                    print(f"    [OK] TOOL CALL DETECTED: {part.tool_name}")
                    tool_called = True

    if not tool_called:
        print("\n[ERROR] NO TOOL CALLS DETECTED!")
    else:
        print("\n[OK] Tool calling works!")

if __name__ == "__main__":
    asyncio.run(test())
