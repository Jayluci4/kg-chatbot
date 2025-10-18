"""Quick test to see if tool_output is being populated"""
import requests
import json

response = requests.post(
    "http://localhost:8000/api/chat",
    json={"message": "who is FakePersonXYZ123?"},
    timeout=30
)

data = response.json()

print("[OK] Response structure:")
print(json.dumps(data, indent=2))

if data.get("tools_called"):
    print("\n[OK] First tool call:")
    tool = data["tools_called"][0]
    print(f"  tool_name: {tool.get('tool_name')}")
    print(f"  tool_input: {tool.get('tool_input')}")
    print(f"  tool_output: {tool.get('tool_output')}")
    print(f"  tool_output length: {len(tool.get('tool_output', ''))}")
