"""
config/settings.py
------------------
Centralized configuration management using environment variables.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────────
# Project Paths
# ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "outputs")))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ──────────────────────────────────────────────
# LLM Settings — Multi-model routing
# ──────────────────────────────────────────────
# Default model (used for all agents unless overridden)
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "google_genai:gemini-2.0-flash")

# Fast/cheap model for lightweight agents (planner, decomposer, stakeholder)
GEMINI_MODEL_FAST: str = os.getenv("GEMINI_MODEL_FAST", GEMINI_MODEL)

# Powerful model for complex reasoning agents (architecture, risk, QA)
GEMINI_MODEL_POWERFUL: str = os.getenv(
    "GEMINI_MODEL_POWERFUL",
    os.getenv("GEMINI_MODEL", "google_genai:gemini-2.0-flash"),
)

GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")

# ──────────────────────────────────────────────
# Optional API Keys
# ──────────────────────────────────────────────
# Tavily API key for real web search in the research agent (optional)
# If not set, falls back to DuckDuckGo (no key required)
TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")

# ──────────────────────────────────────────────
# Agent Runtime Settings
# ──────────────────────────────────────────────
AGENT_MAX_RETRIES: int = int(os.getenv("AGENT_MAX_RETRIES", "3"))
AGENT_TIMEOUT_SECONDS: int = int(os.getenv("AGENT_TIMEOUT_SECONDS", "120"))

# Enable LangGraph in-memory checkpointing so failed runs can be inspected
ENABLE_CHECKPOINTING: bool = os.getenv("ENABLE_CHECKPOINTING", "true").lower() == "true"

# ──────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
