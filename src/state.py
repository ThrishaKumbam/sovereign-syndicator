"""
Shared state schema for The Sovereign Syndicator.

SovereignState flows through every node in the LangGraph graph.
Pydantic models define the structured data within the state.
"""

from __future__ import annotations
from typing import Annotated, Optional
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


# ── Pydantic data models ──────────────────────────────────────────────────────

class ResearchResult(BaseModel):
    """A single research finding returned by the Researcher agent."""
    title: str = Field(description="Article or post title")
    url: str = Field(description="Source URL")
    summary: str = Field(description="Brief summary of the content")
    relevance_score: float = Field(
        default=0.0,
        description="Relevance to the topic, 0.0–1.0"
    )
    published_date: Optional[str] = Field(
        default=None,
        description="Publication date if available"
    )


class PlatformDraft(BaseModel):
    """A generated draft for a specific social media platform."""
    platform: str = Field(description="Platform name: linkedin | twitter | reddit")
    content: str = Field(description="The draft text content")
    metadata: dict = Field(
        default_factory=dict,
        description="Platform-specific extras (e.g. hashtags, subreddit, thread_tweets)"
    )


class AuditResult(BaseModel):
    """Outcome of the Reviewer agent's validation for one platform."""
    platform: str
    passed: bool = Field(description="True if draft passed all checks")
    issues: list[str] = Field(
        default_factory=list,
        description="List of specific problems found"
    )
    feedback: str = Field(
        default="",
        description="Actionable feedback for Draft Creator if revision needed"
    )


class PublishResult(BaseModel):
    """Result of a publishing attempt for one platform."""
    platform: str
    success: bool
    post_url: Optional[str] = Field(default=None, description="URL of the published post")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    mock: bool = Field(default=True, description="True if this was a mock publish")


# ── LangGraph shared state ────────────────────────────────────────────────────

class SovereignState(TypedDict):
    """
    The single source of truth that flows through every node in the graph.
    Each agent reads from and writes to this state.
    """

    # Input
    topic: str                                    # User-provided research topic
    persona: str                                  # E.g., "CS Grad Student"
    target_platforms: list[str]                   # e.g. ["linkedin", "twitter", "reddit"]
    model: str                                    # Selected LLM model
    max_retries: int                              # Selected max retries

    # Researcher output
    raw_research: list[ResearchResult]            # Top N research results

    # Draft Creator output
    drafts: dict[str, PlatformDraft]             # Keyed by platform name

    # Reviewer output
    audit_results: dict[str, AuditResult]        # Keyed by platform name
    retry_count: int                              # Current self-correction attempt (max 2)

    # HITL gate
    human_approved: bool                          # Set to True after human approval

    # Publisher output
    publish_results: dict[str, PublishResult]    # Keyed by platform name

    # Agent communication log (append-only via add_messages)
    messages: Annotated[list[BaseMessage], add_messages]
