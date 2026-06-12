"""
Configuration loader for The Sovereign Syndicator.
Reads all settings from the .env file.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── LLM ──────────────────────────────────────────────────────────────────────
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL: str = "gpt-4o-mini"          # Budget-friendly, strong performance

# ── Research ─────────────────────────────────────────────────────────────────
TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")
MAX_RESEARCH_RESULTS: int = 5            # Top N results to keep per run

# ── Agent behaviour ───────────────────────────────────────────────────────────
MAX_AUDIT_RETRIES: int = 2               # Reviewer retries before giving up
PERSONA: str = "CS Grad Student"        # Fixed persona for content generation

# ── Social media (placeholders — fill .env when ready) ───────────────────────
LINKEDIN_CLIENT_ID: str      = os.getenv("LINKEDIN_CLIENT_ID", "")
LINKEDIN_CLIENT_SECRET: str  = os.getenv("LINKEDIN_CLIENT_SECRET", "")
LINKEDIN_ACCESS_TOKEN: str   = os.getenv("LINKEDIN_ACCESS_TOKEN", "")

TWITTER_API_KEY: str         = os.getenv("TWITTER_API_KEY", "")
TWITTER_API_SECRET: str      = os.getenv("TWITTER_API_SECRET", "")
TWITTER_ACCESS_TOKEN: str    = os.getenv("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_SECRET: str   = os.getenv("TWITTER_ACCESS_SECRET", "")

DISCORD_WEBHOOK_URL: str     = os.getenv("DISCORD_WEBHOOK_URL", "")

# ── Derived helpers ───────────────────────────────────────────────────────────
TWITTER_CREDENTIAL_NAMES = [
    "TWITTER_API_KEY",
    "TWITTER_API_SECRET",
    "TWITTER_ACCESS_TOKEN",
    "TWITTER_ACCESS_SECRET",
]

TWITTER_CREDENTIAL_VALUES = [
    TWITTER_API_KEY,
    TWITTER_API_SECRET,
    TWITTER_ACCESS_TOKEN,
    TWITTER_ACCESS_SECRET,
]

def is_linkedin_configured() -> bool:
    return bool(LINKEDIN_ACCESS_TOKEN)

def is_twitter_configured() -> bool:
    return all(TWITTER_CREDENTIAL_VALUES)

def is_twitter_partially_configured() -> bool:
    return any(bool(value) for value in TWITTER_CREDENTIAL_VALUES) and not all(TWITTER_CREDENTIAL_VALUES)

def is_discord_configured() -> bool:
    return bool(DISCORD_WEBHOOK_URL)

def validate_required_keys() -> None:
    """Raise early if mandatory keys are missing."""
    missing = []
    if not OPENAI_API_KEY:
        missing.append("OPENAI_API_KEY")
    if not TAVILY_API_KEY:
        missing.append("TAVILY_API_KEY")
    if missing:
        raise EnvironmentError(
            f"Missing required environment variables: {', '.join(missing)}\n"
            "Please add them to your .env file."
        )

    if is_twitter_partially_configured():
        missing = [
            name for name, value in zip(TWITTER_CREDENTIAL_NAMES, TWITTER_CREDENTIAL_VALUES)
            if not value
        ]
        raise EnvironmentError(
            "Incomplete Twitter credentials detected. "
            "Please set all of the following in your .env file or clear them to use mock Twitter mode:\n"
            f"{', '.join(missing)}"
        )
