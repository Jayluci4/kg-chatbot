"""
Test backend API with various queries to verify tool calling
"""
import requests
import json

BASE_URL = "http://localhost:8000"

# Test cases covering different tool scenarios
test_cases = [
    {
        "name": "Test 1: Simple person search",
        "query": "who is kunal shah?",
        "expected_tool": "search_person"
    },
    {
        "name": "Test 2: Warm intro request",
        "query": "how can i get an intro to accel partners?",
        "expected_tool": "find_warm_intro_to_investor"
    },
    {
        "name": "Test 3: Investor search by sector",
        "query": "find FinTech investors in Bengaluru",
        "expected_tool": "search_investors_by_sector"
    },
    {
        "name": "Test 4: Multiple people search",
        "query": "find rahul jain",
        "expected_tool": "search_person"
    },
]

print("[OK] Testing Startt Chatbot Backend API")
print("=" * 80)

# Test health endpoint first
print("\n[1/5] Testing health endpoint...")
response = requests.get(f"{BASE_URL}/api/health")
if response.status_code == 200:
    health = response.json()
    print(f"[OK] Status: {health['status']}")
    print(f"[OK] Neo4j connected: {health['neo4j_connected']}")
else:
    print(f"[ERROR] Health check failed: {response.status_code}")
    exit(1)

# Test each query
for i, test in enumerate(test_cases, start=2):
    print(f"\n[{i}/5] {test['name']}")
    print(f"Query: \"{test['query']}\"")
    print(f"Expected tool: {test['expected_tool']}")
    print("-" * 80)

    try:
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json={"message": test["query"]},
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()

            # Check if tools were called
            tools_called = result.get("tools_called", [])
            if not tools_called:
                print("[ERROR] No tools called!")
                print(f"Response: {result['content'][:200]}...")
            else:
                print(f"[OK] Tools called: {len(tools_called)}")
                for tool in tools_called:
                    print(f"  - {tool['tool_name']}({tool.get('tool_input', {})})")

                # Verify expected tool was called
                tool_names = [t['tool_name'] for t in tools_called]
                if test['expected_tool'] in tool_names:
                    print(f"[OK] Expected tool '{test['expected_tool']}' was called")
                else:
                    print(f"[WARNING] Expected '{test['expected_tool']}' but got {tool_names}")

            # Show response preview
            content = result['content']
            preview = content[:300] + "..." if len(content) > 300 else content
            print(f"\nResponse preview:\n{preview}")

        else:
            print(f"[ERROR] Request failed: {response.status_code}")
            print(f"Error: {response.text}")

    except requests.exceptions.Timeout:
        print("[ERROR] Request timed out after 30 seconds")
    except Exception as e:
        print(f"[ERROR] Exception: {str(e)}")

print("\n" + "=" * 80)
print("[OK] Backend testing complete")
