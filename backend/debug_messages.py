"""Debug script to inspect Pydantic AI message structure"""
import asyncio
from agent.startt_agent import agent
from db.neo4j import get_neo4j

async def main():
    neo4j = get_neo4j()
    deps = {"neo4j": neo4j}

    result = await agent.run("who is FakePersonXYZ123?", deps=deps)

    all_messages = result.all_messages()

    print(f"[OK] Total messages: {len(all_messages)}")
    print()

    for i, msg in enumerate(all_messages):
        print(f"Message {i}:")
        print(f"  Type: {type(msg).__name__}")
        print(f"  Has parts: {hasattr(msg, 'parts')}")

        if hasattr(msg, 'parts'):
            print(f"  Parts count: {len(msg.parts)}")
            for j, part in enumerate(msg.parts):
                print(f"    Part {j}:")
                print(f"      Type: {type(part).__name__}")
                print(f"      Attributes: {dir(part)[:20]}")  # Show first 20 attrs

                # Check specific attributes
                if hasattr(part, 'tool_name'):
                    print(f"      tool_name: {part.tool_name}")
                if hasattr(part, 'content'):
                    content_preview = str(part.content)[:100]
                    print(f"      content: {content_preview}...")
        print()

if __name__ == "__main__":
    asyncio.run(main())
