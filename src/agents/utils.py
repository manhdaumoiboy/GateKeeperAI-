"""Utility functions cho agent nodes.

Requirements: 13.1, 13.2, 13.5, 13.6
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from functools import wraps
from typing import Any

logger = logging.getLogger(__name__)


def safe_node_wrapper(node_fn: Callable) -> Callable:
    """Wrap node function with error handling.

    - DatabaseError / connection errors → re-raise (let route handle as 503)
    - Other Exception → log + generic error response tiếng Việt

    KHÔNG log qr_token, otp_code, token_hash, otp_hash.
    """

    @wraps(node_fn)
    async def wrapped(state: dict[str, Any]) -> dict[str, Any]:
        try:
            return await node_fn(state)
        except Exception as e:
            # Check if it's a DB error that should bubble up
            exc_type_name = type(e).__name__.lower()
            exc_str = str(e).lower()
            if (
                "database" in exc_type_name
                or "operational" in exc_type_name
                or "connection" in exc_str
                or "database" in exc_str
            ):
                raise

            # Log error with context, excluding sensitive fields
            logger.error(
                "Node error in %s",
                node_fn.__name__,
                extra={
                    "conversation_id": state.get("conversation_id"),
                    "resident_id": state.get("resident_id"),
                },
                exc_info=True,
            )

            return {
                "error": str(e),
                "response": "Đã có lỗi xảy ra, bạn thử lại nhé.",
            }

    return wrapped
