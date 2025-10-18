"""Quick script to check actual KG statistics"""
import sys
sys.path.insert(0, '.')

from db.neo4j import get_neo4j

neo4j = get_neo4j()

# Check all node counts
queries = {
    "Person nodes": "MATCH (p:Person) RETURN count(p) as count",
    "Company nodes": "MATCH (c:Company) RETURN count(c) as count",
    "Investor nodes": "MATCH (i:Investor) RETURN count(i) as count",
    "Total nodes": "MATCH (n) RETURN count(n) as count",
    "Total relationships": "MATCH ()-[r]->() RETURN count(r) as count",
}

print("[OK] Checking Knowledge Graph Statistics...")
print("=" * 60)

for label, query in queries.items():
    result = neo4j.run_query(query)
    count = result[0]["count"]
    print(f"{label:30s}: {count:,}")

print("=" * 60)
