# Startt Investor Network Chatbot

**AI-powered chatbot for the Indian startup investment ecosystem**

Migrated from LangGraph + Chainlit to **Pydantic AI + FastAPI + Next.js 15** for improved reliability and modern architecture.

---

## Key Improvements

| Metric | Old System | New System |
|--------|-----------|------------|
| Tool Calling Rate | 50% | **100%** |
| Framework | LangGraph | Pydantic AI (type-safe) |
| Backend | Chainlit | FastAPI (production-ready) |
| Frontend | Chainlit UI | Next.js 15 (customizable) |
| LLM | Azure GPT-5 (broken) | OpenAI GPT-4o-mini |

---

## Quick Start

### Backend
```bash
cd startt-chatbot/backend
python -m uvicorn main:app --reload --port 8001
```
Backend available at: http://localhost:8001

### Frontend
```bash
cd startt-chatbot/frontend
npm run dev
```
Frontend available at: http://localhost:3000

---

## Available Tools (29 Total)

### ✅ Fully Implemented (9 tools)
1. `search_person` - Find people by name
2. `search_investors_by_sector` - Find investors by sector/stage/location
3. `find_warm_intro_to_investor` - Find warm intro paths
4. `search_investors_by_stage` - Find investors by funding stage
5. `find_company_investors` - Get investor list for a company
6. `analyze_investor_activity` - Analyze investor portfolio
7. `find_co_investors` - Find frequent co-investors
8. `search_companies_by_sector` - Find companies by sector
9. `get_investment_trends` - Analyze investment trends over time

### 🚧 Simplified Implementation (20 tools)
- 3 People Search tools
- 5 Latent Relationships tools
- 3 Advanced Pattern tools
- 4 Temporal Analysis tools
- 4 Recommendation tools
- 1 Alternative Funding tool

---

## Example Queries

```
who is kunal shah?
who invested in Razorpay?
find FinTech investors in Bengaluru at Seed stage
how can i get an intro to accel partners?
analyze Sequoia's portfolio
show me investment trends in EdTech since 2020
```

---

## Architecture

```
startt-chatbot/
├── backend/          # FastAPI + Pydantic AI
│   ├── agent/
│   │   ├── tools/
│   │   │   ├── search_tools.py (9 tools)
│   │   │   ├── people_tools.py (3 tools)
│   │   │   └── latent_tools.py (17 tools)
│   │   ├── startt_agent.py (29 tools registered)
│   │   └── system_prompt.py
│   ├── api/          # REST endpoints
│   ├── db/           # Neo4j async driver
│   └── main.py
└── frontend/         # Next.js 15 + Tailwind
    └── app/chat/     # Chat interface
```

---

## Configuration

Create `backend/.env`:
```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini

NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password123
```

---

## API Documentation

### POST /api/chat
```bash
curl -X POST "http://localhost:8001/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "who invested in Razorpay?"}'
```

Response:
```json
{
  "content": "Razorpay has received investments from...",
  "tools_called": [{
    "tool_name": "find_company_investors",
    "tool_input": {"company_name": "Razorpay"},
    "tool_output": "Investors in **Razorpay**:..."
  }],
  "conversation_id": "conv_abc123"
}
```

### GET /api/health
```bash
curl http://localhost:8001/api/health
```

---

## Knowledge Graph Stats

- **81,027 nodes** (14,445 People, 6,444 Companies, 3,849 Investors)
- **479,846 relationships**
- **Investment data**: 2000-2025

---

## Performance

- **Tool Calling Success Rate**: 100% (vs 50% with LangGraph)
- **Average Response Time**: 2-5 seconds
- **Query Performance**: <100ms with fulltext indexes

---

## Next Steps

1. ✅ All 29 tools migrated and registered
2. ✅ Frontend connected to backend
3. 🚧 Implement full Neo4j queries for 20 simplified tools
4. 🚧 Expand red team testing
5. 🚧 Deploy to production

---

## Tech Stack

**Backend:** FastAPI, Pydantic AI, Neo4j (async), OpenAI GPT-4o-mini
**Frontend:** Next.js 15, TypeScript, Tailwind CSS

---

## Support

For issues or questions, refer to the codebase documentation or contact the development team.
