"""Property-based tests for conversation store factory.

Feature: gatekeeper-agent
Properties 13, 16: Conversation isolation (factory behavior), history limit config.
**Validates: Requirements 11.4, 11.5, 11.6**
"""
from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st
from langgraph.checkpoint.memory import MemorySaver

from src.config import get_settings
from src.services.conversation_store import get_conversation_store

# ===========================================================================
# Property 13: Conversation isolation — factory returns appropriate type
# ===========================================================================


@settings(max_examples=50)
@given(
    env=st.sampled_from(["development", "test"]),
)
def test_property13_dev_test_returns_memory_saver(env: str):
    """Property 13: For development/test environments, factory returns MemorySaver.

    Each call returns a new instance, ensuring isolation between conversations.

    **Validates: Requirements 11.4, 11.5**
    """
    store = get_conversation_store(env)
    assert isinstance(store, MemorySaver)


def test_property13_production_requires_database_url():
    """Property 13: Production environment without database_url raises ValueError.

    **Validates: Requirements 11.4, 11.5**
    """
    import pytest

    with pytest.raises(ValueError, match="database_url"):
        get_conversation_store("production", database_url=None)


@settings(max_examples=20)
@given(
    env=st.sampled_from(["development", "test"]),
)
def test_property13_separate_instances_for_isolation(env: str):
    """Property 13: Each call to factory returns a separate instance.

    This ensures that different conversations (even across residents)
    get separate store instances when created independently.

    **Validates: Requirements 11.4, 11.5**
    """
    store_a = get_conversation_store(env)
    store_b = get_conversation_store(env)
    # They should be separate instances (not shared state)
    assert store_a is not store_b


# ===========================================================================
# Property 16: History limit — max_conversation_history config is 10
# ===========================================================================


def test_property16_max_conversation_history_is_10():
    """Property 16: The max_conversation_history setting is 10.

    This config controls how many history turns are loaded.

    **Validates: Requirements 11.6**
    """
    settings_obj = get_settings()
    assert settings_obj.max_conversation_history == 10
