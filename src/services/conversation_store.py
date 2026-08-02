"""Factory cho conversation checkpointer.

Trả MemorySaver cho dev/test, PostgresSaver cho prod.
"""

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver


def get_conversation_store(
    env: str, database_url: str | None = None
) -> BaseCheckpointSaver:
    """Factory: trả MemorySaver cho dev/test, PostgresSaver cho prod.

    Args:
        env: Môi trường hiện tại ("development", "test", "production").
        database_url: Connection string cho PostgreSQL (bắt buộc khi env=production).

    Returns:
        BaseCheckpointSaver instance phù hợp với môi trường.

    Raises:
        ValueError: Khi env là production nhưng thiếu database_url.
    """
    if env in ("development", "test"):
        return MemorySaver()

    if not database_url:
        raise ValueError("database_url is required for production environment")

    from langgraph.checkpoint.postgres import PostgresSaver

    return PostgresSaver.from_conn_string(database_url)
