"""
Chat API endpoint with streaming support
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import json
import logging
from datetime import datetime
import uuid

from models.chat import ChatRequest, ChatResponse, ToolCall
from agent.startt_agent import run_agent
from db.neo4j import get_neo4j

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Process a chat message and return response with tool calls.

    This is the non-streaming endpoint for simpler clients.
    For streaming, use /api/chat/stream instead.
    """
    try:
        neo4j = get_neo4j()

        # Run agent
        result = await run_agent(request.message, neo4j)

        # Generate or use existing conversation ID
        conv_id = request.conversation_id or f"conv_{uuid.uuid4().hex[:12]}"

        # Build response
        response = ChatResponse(
            content=result["content"],
            tools_called=[
                ToolCall(
                    tool_name=tool["tool_name"],
                    tool_input=tool["tool_input"],
                    tool_output=tool.get("tool_output"),
                )
                for tool in result["tools_called"]
            ],
            conversation_id=conv_id,
        )

        logger.info(f"[OK] Chat completed. Tools called: {len(response.tools_called)}")
        return response

    except Exception as e:
        logger.error(f"[ERROR] Chat failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Process a chat message with streaming response (SSE).

    Returns Server-Sent Events stream with:
    - Tool call events (when tools are executed)
    - Content chunks (as response is generated)
    - Done event (when complete)
    """

    async def generate():
        try:
            neo4j = get_neo4j()
            conv_id = request.conversation_id or f"conv_{uuid.uuid4().hex[:12]}"

            # Send start event
            yield f"data: {json.dumps({'type': 'start', 'conversation_id': conv_id})}\n\n"

            # Run agent (for POC, we'll return the full result at once)
            # TODO: In production, stream token-by-token using agent.run_stream()
            result = await run_agent(request.message, neo4j)

            # Send tool call events
            for tool in result["tools_called"]:
                event = {
                    "type": "tool_call",
                    "tool_name": tool["tool_name"],
                    "tool_input": tool["tool_input"],
                }
                yield f"data: {json.dumps(event)}\n\n"

            # Send content (in chunks for better UX)
            content = result["content"]
            chunk_size = 50  # characters per chunk
            for i in range(0, len(content), chunk_size):
                chunk = content[i : i + chunk_size]
                event = {"type": "content", "content": chunk}
                yield f"data: {json.dumps(event)}\n\n"

            # Send done event
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

            logger.info(f"[OK] Streaming completed. Tools: {len(result['tools_called'])}")

        except Exception as e:
            logger.error(f"[ERROR] Streaming failed: {str(e)}")
            error_event = {"type": "error", "error": str(e)}
            yield f"data: {json.dumps(error_event)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
