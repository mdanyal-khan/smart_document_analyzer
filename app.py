"""
app.py
------
Entry point for the Smart Document Analyzer Streamlit app.

Responsibilities kept deliberately narrow: read sidebar input, run the
LCEL analysis chain built in chains.py, and hand results to the
components/ layer for rendering. All prompt engineering, chain wiring,
and text utilities live in their own modules so this file stays short
and readable.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from chains import build_analysis_chain
from components.results import render_results
from components.sidebar import render_sidebar
from config import APP_ICON, APP_TAGLINE, APP_TITLE, DEFAULT_MODEL, GenerationConfig
from document_loader import (
    CorruptDocumentError,
    DocumentError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
    load_document,
)
from utils import friendly_error_message

st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout="wide")

# ---------------------------------------------------------------------------
# Minimal custom CSS: subtle spacing + dark-theme-friendly card styling.
# Streamlit already adapts to the user's OS/browser theme; this just
# tightens spacing and adds a soft border that reads well in both themes.
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .block-container { padding-top: 2rem; padding-bottom: 3rem; }
    div[data-testid="stExpander"] {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 10px;
    }
    div[data-testid="stMetric"] {
        background: rgba(128, 128, 128, 0.08);
        border-radius: 10px;
        padding: 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
if "results" not in st.session_state:
    st.session_state.results = None
if "document_text" not in st.session_state:
    st.session_state.document_text = None
if "last_error" not in st.session_state:
    st.session_state.last_error = None

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title(f"{APP_ICON} {APP_TITLE}")
st.caption(APP_TAGLINE)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
sidebar_state = render_sidebar()

if sidebar_state.clear_clicked:
    st.session_state.results = None
    st.session_state.document_text = None
    st.session_state.last_error = None
    st.session_state.quiz_submitted = False
    st.session_state.quiz_attempt = 0
    st.rerun()

# ---------------------------------------------------------------------------
# Handle "Analyze Document" click
# ---------------------------------------------------------------------------
if sidebar_state.analyze_clicked:
    st.session_state.last_error = None

    if sidebar_state.uploaded_file is None:
        st.session_state.last_error = "Please upload a document before analyzing."
    else:
        progress = st.progress(0, text="Reading document...")
        try:
            # Step 1: extract text (PDF / TXT), with specific, friendly errors.
            document_text = load_document(sidebar_state.uploaded_file)
            st.session_state.document_text = document_text
            progress.progress(25, text="Document loaded. Building LCEL chain...")

            gen_config = GenerationConfig(
                model=DEFAULT_MODEL,
                temperature=sidebar_state.temperature,
                max_new_tokens=sidebar_state.max_new_tokens,
                top_p=sidebar_state.top_p,
            )
            chain = build_analysis_chain(gen_config)
            progress.progress(45, text="Analyzing with the model (summary, keywords, quiz...)")

            with st.spinner("Running RunnableParallel across all analysis tasks..."):
                results = chain.invoke({"document": document_text})

            progress.progress(100, text="Done!")
            st.session_state.results = results

        except UnsupportedFileTypeError as exc:
            st.session_state.last_error = friendly_error_message(exc)
        except EmptyDocumentError as exc:
            st.session_state.last_error = friendly_error_message(exc)
        except CorruptDocumentError as exc:
            st.session_state.last_error = friendly_error_message(exc)
        except DocumentError as exc:
            st.session_state.last_error = friendly_error_message(exc)
        except EnvironmentError as exc:
            st.session_state.last_error = friendly_error_message(exc)
        except TimeoutError as exc:
            st.session_state.last_error = (
                "The request to the model timed out. Please try again."
            )
        except Exception as exc:  # noqa: BLE001 - final safety net for the UI
            message = str(exc).lower()
            if "401" in message or "invalid" in message and "token" in message:
                st.session_state.last_error = (
                    "Invalid Hugging Face API key. Please check your HF_TOKEN in .env."
                )
            elif "rate limit" in message or "429" in message:
                st.session_state.last_error = (
                    "Rate limit reached on the Hugging Face API. Please wait and try again."
                )
            elif "connection" in message or "network" in message:
                st.session_state.last_error = (
                    "Network error while contacting the Hugging Face API. "
                    "Please check your internet connection."
                )
            elif "503" in message or "loading" in message:
                st.session_state.last_error = (
                    "The model is currently loading or unavailable on the Hugging Face "
                    "Inference API. Please wait a moment and try again."
                )
            else:
                st.session_state.last_error = friendly_error_message(exc)
        finally:
            progress.empty()

# ---------------------------------------------------------------------------
# Error display
# ---------------------------------------------------------------------------
if st.session_state.last_error:
    st.error(f"⚠️ {st.session_state.last_error}")

# ---------------------------------------------------------------------------
# Results display
# ---------------------------------------------------------------------------
if st.session_state.results:
    render_results(st.session_state.results)
elif not st.session_state.last_error:
    st.info("👈 Upload a document and click **Analyze Document** to get started.")
