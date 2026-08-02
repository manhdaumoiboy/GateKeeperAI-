"""Conditional edge function: kiểm tra 3 trường bắt buộc.

Trả "issue_pass" nếu đủ trường, "ask_missing_fields" nếu thiếu.
Requirements: 4.1, 4.2, 4.6
"""

from __future__ import annotations

from src.agents.state import AgentState


def validate_fields(state: AgentState) -> str:
    """Conditional edge: kiểm tra 3 trường bắt buộc.

    Returns "issue_pass" if all required fields present,
    "ask_missing_fields" otherwise.
    """
    required = ["visitor_name", "visitor_type", "apartment_code"]
    missing = [f for f in required if not state.get(f)]
    if missing:
        return "ask_missing_fields"
    return "issue_pass"
