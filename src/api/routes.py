"""API routes cho GateKeeper Agent.

Endpoints:
- POST /api/v1/chat — nhận tin nhắn, chạy graph, trả phản hồi
- GET /api/v1/agent/health — health check

Requirements: 11.1, 11.2, 11.4, 11.5, 13.3, 13.4, 13.6, 14.1, 14.2, 14.4, 14.5
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.agents.graph import build_graph
from src.api.deps import SessionContext, get_current_resident
from src.database import get_db
from src.models.schemas import ChatRequest, ChatResponse, PassInfo

router = APIRouter()


@router.post("/api/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    session: SessionContext = Depends(get_current_resident),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Endpoint chính: nhận tin nhắn, chạy agent, trả phản hồi."""
    # Generate conversation_id if missing
    conversation_id = request.conversation_id or str(uuid.uuid4())

    # Build initial state
    initial_state = {
        "message": request.message,
        "resident_id": session.resident_id,
        "conversation_id": conversation_id,
        "db": db,
    }

    # Run graph
    try:
        graph = build_graph()
        result = await graph.ainvoke(initial_state)
    except Exception as exc:
        # Check if DB-related
        if "database" in str(exc).lower() or "connection" in str(exc).lower():
            raise HTTPException(status_code=503, detail="service_unavailable")
        raise HTTPException(status_code=503, detail="service_unavailable")

    # Build response
    pass_info = None
    if result.get("pass_created"):
        pd = result["pass_created"]
        pass_info = PassInfo(**pd) if isinstance(pd, dict) else None
    elif (
        result.get("pass_updated")
        and isinstance(result["pass_updated"], dict)
        and "pass_id" in result["pass_updated"]
    ):
        # Only create PassInfo if it has full data
        if "visitor_name" in result["pass_updated"]:
            pass_info = PassInfo(**result["pass_updated"])

    passes_list = None
    if result.get("queried_passes"):
        passes_list = [PassInfo(**p) for p in result["queried_passes"]]

    return ChatResponse(
        conversation_id=conversation_id,
        response=result.get("response", ""),
        intent=result.get("intent", "unclear"),
        needs_clarification=result.get("needs_clarification", False),
        missing_fields=result.get("missing_fields", []),
        error_code=result.get("error_code"),
        pass_=pass_info,
        qr_token=result.get("qr_token"),
        otp_code=result.get("otp_code"),
        passes=passes_list,
    )


@router.get("/api/v1/agent/health")
async def agent_health(db: Session = Depends(get_db)) -> dict:
    """Health check: model name, graph nodes, DB status."""
    from src.config import get_settings

    settings = get_settings()

    # Check DB
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "disconnected"

    # Get graph nodes
    graph = build_graph()
    node_names = list(graph.nodes.keys()) if hasattr(graph, "nodes") else []

    return {
        "status": "ok",
        "model": settings.model_name,
        "graph_nodes": node_names,
        "database": db_status,
    }
