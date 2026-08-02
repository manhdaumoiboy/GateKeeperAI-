"""LangGraph StateGraph — build_graph() cho GateKeeper Agent.

Xây dựng và compile graph với tất cả nodes và conditional edges.
Nodes cần `db: Session` được wrap trong closure lấy db từ state["db"].

Requirements: 1.1, 4.6, 7.1, 9.1
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from src.agents.nodes import (
    ask_missing_fields,
    ask_which_pass,
    classify_intent,
    extract_visitor_info,
    issue_pass,
    query_passes,
    resolve_apartment,
    resolve_target_pass,
    respond,
    revoke_pass,
    update_pass,
    validate_fields,
)
from src.agents.state import AgentState

# ---------------------------------------------------------------------------
# Conditional edge functions
# ---------------------------------------------------------------------------


def _route_after_classify(state: AgentState) -> str:
    """Route sau classify_intent dựa trên intent."""
    intent = state.get("intent", "unclear")
    mapping = {
        "create": "extract_visitor_info",
        "update": "resolve_target_pass",
        "query": "query_passes",
        "unclear": "respond",
    }
    return mapping.get(intent, "respond")


def _route_after_resolve_apartment(state: AgentState) -> str:
    """Route sau resolve_apartment: nếu có error_code → respond, else → validate_fields."""
    error_code = state.get("error_code")
    if error_code in ("no_apartment", "apartment_not_owned", "apartment_ambiguous"):
        return "respond"
    return "validate_fields"


def _route_after_resolve_target_pass(state: AgentState) -> str:
    """Route sau resolve_target_pass dựa trên kết quả.

    - error_code == pass_not_found → respond
    - error_code == pass_ambiguous → ask_which_pass
    - Có target_pass_id → kiểm tra revoke hay update
    """
    error_code = state.get("error_code")

    if error_code == "pass_not_found":
        return "respond"
    if error_code == "pass_ambiguous":
        return "ask_which_pass"

    # Có target_pass_id → kiểm tra tin nhắn chứa từ khoá thu hồi hay không
    message = state.get("message", "").lower()
    revoke_keywords = ["huỷ", "hủy", "thu hồi", "revoke", "xoá", "xóa", "chặn", "cancel"]
    if any(kw in message for kw in revoke_keywords):
        return "revoke_pass"
    return "update_pass"


# ---------------------------------------------------------------------------
# Node wrappers for db-requiring nodes
# ---------------------------------------------------------------------------


async def _resolve_apartment_wrapper(state: AgentState) -> dict:
    """Wrap resolve_apartment: lấy db từ state."""
    db = state.get("db")  # type: ignore[arg-type]
    return await resolve_apartment(state, db)


async def _issue_pass_wrapper(state: AgentState) -> dict:
    """Wrap issue_pass: lấy db từ state."""
    db = state.get("db")  # type: ignore[arg-type]
    return await issue_pass(state, db)


async def _resolve_target_pass_wrapper(state: AgentState) -> dict:
    """Wrap resolve_target_pass: lấy db từ state."""
    db = state.get("db")  # type: ignore[arg-type]
    return await resolve_target_pass(state, db)


async def _update_pass_wrapper(state: AgentState) -> dict:
    """Wrap update_pass: lấy db từ state."""
    db = state.get("db")  # type: ignore[arg-type]
    return await update_pass(state, db)


async def _revoke_pass_wrapper(state: AgentState) -> dict:
    """Wrap revoke_pass: lấy db từ state."""
    db = state.get("db")  # type: ignore[arg-type]
    return await revoke_pass(state, db)


async def _query_passes_wrapper(state: AgentState) -> dict:
    """Wrap query_passes: lấy db từ state."""
    db = state.get("db")  # type: ignore[arg-type]
    return await query_passes(state, db)


# ---------------------------------------------------------------------------
# validate_fields wrapper — conditional edge cần là function thuần
# ---------------------------------------------------------------------------


def _validate_fields_edge(state: AgentState) -> str:
    """Conditional edge: kiểm tra trường bắt buộc, route issue_pass hoặc ask_missing_fields."""
    return validate_fields(state)


# ---------------------------------------------------------------------------
# build_graph
# ---------------------------------------------------------------------------


def build_graph() -> StateGraph:
    """Xây dựng và compile LangGraph StateGraph cho GateKeeper Agent.

    Returns:
        CompiledGraph (StateGraph.compile()) sẵn sàng invoke.
    """
    graph = StateGraph(AgentState)

    # --- Add nodes ---
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("extract_visitor_info", extract_visitor_info)
    graph.add_node("resolve_apartment", _resolve_apartment_wrapper)
    graph.add_node("ask_missing_fields", ask_missing_fields)
    graph.add_node("issue_pass", _issue_pass_wrapper)
    graph.add_node("resolve_target_pass", _resolve_target_pass_wrapper)
    graph.add_node("ask_which_pass", ask_which_pass)
    graph.add_node("update_pass", _update_pass_wrapper)
    graph.add_node("revoke_pass", _revoke_pass_wrapper)
    graph.add_node("query_passes", _query_passes_wrapper)
    graph.add_node("respond", respond)

    # --- Add edges ---

    # START → classify_intent
    graph.add_edge(START, "classify_intent")

    # classify_intent → conditional
    graph.add_conditional_edges(
        "classify_intent",
        _route_after_classify,
        {
            "extract_visitor_info": "extract_visitor_info",
            "resolve_target_pass": "resolve_target_pass",
            "query_passes": "query_passes",
            "respond": "respond",
        },
    )

    # extract_visitor_info → resolve_apartment
    graph.add_edge("extract_visitor_info", "resolve_apartment")

    # resolve_apartment → conditional (error → respond, else → validate_fields)
    graph.add_conditional_edges(
        "resolve_apartment",
        _route_after_resolve_apartment,
        {
            "respond": "respond",
            "validate_fields": "validate_fields",
        },
    )

    # validate_fields (virtual node for conditional edge) → issue_pass | ask_missing_fields
    # validate_fields is a conditional edge function, not a real node.
    # We use add_node with the edge function to route based on state.
    # Actually, LangGraph supports conditional edges from a node.
    # Since validate_fields is a routing function (not a node that modifies state),
    # we add it as a node that just passes through, then use conditional edge.
    # The cleanest approach: add validate_fields as a pass-through node
    # that computes nothing but serves as a routing point.
    graph.add_node("validate_fields", _noop_node)
    graph.add_conditional_edges(
        "validate_fields",
        _validate_fields_edge,
        {
            "issue_pass": "issue_pass",
            "ask_missing_fields": "ask_missing_fields",
        },
    )

    # resolve_target_pass → conditional
    graph.add_conditional_edges(
        "resolve_target_pass",
        _route_after_resolve_target_pass,
        {
            "respond": "respond",
            "ask_which_pass": "ask_which_pass",
            "update_pass": "update_pass",
            "revoke_pass": "revoke_pass",
        },
    )

    # Terminal edges: nodes that go to respond
    graph.add_edge("issue_pass", "respond")
    graph.add_edge("update_pass", "respond")
    graph.add_edge("revoke_pass", "respond")
    graph.add_edge("query_passes", "respond")

    # Terminal edges: nodes that go to END
    graph.add_edge("ask_missing_fields", END)
    graph.add_edge("ask_which_pass", END)
    graph.add_edge("respond", END)

    return graph.compile()


async def _noop_node(state: AgentState) -> dict:
    """No-op node: serves as routing point for validate_fields conditional edge."""
    return {}


# Module-level compiled graph instance for backward compatibility
agent = build_graph()
