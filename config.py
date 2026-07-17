"""
config.py
---------
Central configuration for the Smart Document Analyzer.

Keeping every tunable value in one place (model name, generation
parameters, file limits, UI text) makes the rest of the codebase easy
to read and makes it trivial to swap models or adjust behaviour
without touching business logic elsewhere.
"""

import os
from dataclasses import dataclass
from typing import Final

import streamlit as st
from dotenv import load_dotenv

# Load variables from .env into the process environment. This is a no-op
# on Streamlit Cloud (there is no .env file there), which is why the
# st.secrets fallback below exists.
load_dotenv()


def _get_groq_api_key() -> str | None:
    """Resolve the Groq API key from either source Streamlit apps use.

    - Local development: a .env file, read via python-dotenv above and
      exposed through os.getenv.
    - Streamlit Community Cloud: the app's "Secrets" panel, which
      Streamlit exposes as st.secrets (backed by a managed
      secrets.toml) rather than real environment variables — a plain
      os.getenv() call never sees anything entered there.
    """
    key = os.getenv("GROQ_API_KEY")
    if key:
        return key

    try:
        return st.secrets["GROQ_API_KEY"]
    except (KeyError, FileNotFoundError, st.errors.StreamlitAPIException):
        return None


# ---------------------------------------------------------------------------
# Groq credentials
# ---------------------------------------------------------------------------
GROQ_API_KEY: Final[str | None] = _get_groq_api_key()

# ---------------------------------------------------------------------------
# Model configuration
# ---------------------------------------------------------------------------
# Single fixed model. No dropdown, no picking — this app only ever
# talks to Llama 3.3 70B Versatile, served by Groq's LPU inference API.
DEFAULT_MODEL: Final[str] = "llama-3.3-70b-versatile"

# ---------------------------------------------------------------------------
# Default generation parameters (overridable from the settings panel)
# ---------------------------------------------------------------------------
DEFAULT_TEMPERATURE: Final[float] = 0.3
DEFAULT_MAX_NEW_TOKENS: Final[int] = 1024
DEFAULT_TOP_P: Final[float] = 0.9

# ---------------------------------------------------------------------------
# Document handling
# ---------------------------------------------------------------------------
SUPPORTED_EXTENSIONS: Final[list[str]] = ["pdf", "txt"]
MAX_FILE_SIZE_MB: Final[int] = 15
# Rough average adult reading speed, used for the "estimated reading time".
WORDS_PER_MINUTE: Final[int] = 200
# Guard against sending an enormous document straight into the prompt.
MAX_CHARACTERS_FOR_LLM: Final[int] = 12000


@dataclass(frozen=True)
class GenerationConfig:
    """Bundles the parameters that control text generation.

    Using a small dataclass instead of passing three loose arguments
    around keeps function signatures clean and makes it obvious what
    a "generation configuration" means in this codebase.
    """

    model: str = DEFAULT_MODEL
    temperature: float = DEFAULT_TEMPERATURE
    max_new_tokens: int = DEFAULT_MAX_NEW_TOKENS
    top_p: float = DEFAULT_TOP_P


APP_TITLE: Final[str] = "Smart Document Analyzer"
APP_ICON: Final[str] = "📄"
APP_TAGLINE: Final[str] = (
    "Upload a document and let LangChain Runnables (LCEL) summarize, "
    "analyze, and quiz you on it — all in one pass."
)
