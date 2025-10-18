"""
Direct test of Pydantic AI agent to see result structure
"""
import asyncio
import sys
sys.path.insert(0, '.')

from agent.startt_agent import agent
from db.neo4j import get_neo4j

async def test_agent():
    neo4j = get_neo4j()
    deps = {"neo4j": neo4j}

    print("[OK] Testing Pydantic AI agent directly...")
    print("=" * 80)

    message = "who is kunal shah?"
    print(f"Query: {message}")
    print("-" * 80)

    try:
        result = await agent.run(message, deps=deps)

        print(f"\n[OK] Agent run completed!")
        print(f"Result type: {type(result)}")
        print(f"Result attributes: {dir(result)}")
        print("\n" + "-" * 80)

        # Try different ways to access the result
        print("\nTrying different ways to access result:")

        if hasattr(result, 'data'):
            print(f"  result.data: {result.data}")
        else:
            print("  result.data: NOT FOUND")

        if hasattr(result, 'output'):
            print(f"  result.output: {result.output}")
        else:
            print("  result.output: NOT FOUND")

        if hasattr(result, 'messages'):
            print(f"  result.messages(): {result.messages()}")

        if hasattr(result, 'all_messages'):
            all_msgs = result.all_messages()
            print(f"  result.all_messages() count: {len(all_msgs)}")

            for i, msg in enumerate(all_msgs):
                print(f"\n  Message {i}: {type(msg)}")
                if hasattr(msg, 'parts'):
                    for j, part in enumerate(msg.parts):
                        print(f"    Part {j}: {type(part)}")
                        if hasattr(part, 'tool_name'):
                            print(f"      Tool: {part.tool_name}")
                        if hasattr(part, 'content'):
                            print(f"      Content: {part.content[:100] if isinstance(part.content, str) else part.content}")

        # Try str()
        print(f"\nstr(result): {str(result)[:200]}")

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()

    neo4j.close()

if __name__ == "__main__":
    asyncio.run(test_agent())
