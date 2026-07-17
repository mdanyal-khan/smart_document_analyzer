"""
app.py
------
Entry point for the Smart Document Analyzer Streamlit app.

Responsibilities kept deliberately narrow: read the main-screen upload
panel, run the LCEL analysis chain built in chains.py, and hand results
to the components/ layer for rendering as a chat-style conversation.
All prompt engineering, chain wiring, and text utilities live in their
own modules so this file stays short and readable.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from chains import build_analysis_chain
from components.main import render_hero, render_upload_panel
from components.results import render_results
from components.sidebar import render_sidebar
from config import APP_ICON, APP_TITLE, DEFAULT_MODEL, GenerationConfig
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
# Claude-inspired theme: warm cream canvas, terracotta accent, soft rounded
# cards, and a chat-like conversation flow instead of a form-heavy dashboard.
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    /*
     * Every color below is DERIVED from Streamlit's own live theme
     * variables (--background-color, --secondary-background-color,
     * --text-color, --primary-color), which Streamlit updates
     * automatically when the person switches between Light and Dark
     * mode from the app menu. Nothing here hardcodes "light" or
     * "dark" — the Claude-style accent/rounding sits on top of
     * whichever theme is active, so text and backgrounds always stay
     * in matching pairs instead of a light card colliding with a
     * dark-mode text color (or vice versa).
     */
    :root {
        --cl-bg: var(--background-color, #F7F5EF);
        --cl-sidebar-bg: var(--secondary-background-color, #EEECE1);
        --cl-card-bg: var(--secondary-background-color, #FFFFFF);
        --cl-text: var(--text-color, #30302C);
        --cl-text-soft: color-mix(in srgb, var(--cl-text) 65%, var(--cl-bg) 35%);
        --cl-border: color-mix(in srgb, var(--cl-text) 16%, transparent);
        --cl-surface-soft: color-mix(in srgb, var(--cl-text) 6%, transparent);
        --cl-accent: #D97757;
        --cl-accent-hover: #C7623F;
        --cl-accent-soft: color-mix(in srgb, var(--cl-accent) 16%, transparent);
        --cl-accent-text: color-mix(in srgb, var(--cl-accent) 75%, var(--cl-text) 25%);
    }

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .stApp { background-color: var(--cl-bg); color: var(--cl-text); }

    #MainMenu, footer { visibility: hidden; }

    .block-container { padding-top: 2rem; padding-bottom: 4rem; max-width: 900px; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: var(--cl-sidebar-bg);
        border-right: 1px solid var(--cl-border);
    }
    section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
    section[data-testid="stSidebar"] * { color: var(--cl-text); }

    .brand-mark {
        display: flex; align-items: center; gap: 0.5rem;
        font-size: 1.05rem; font-weight: 700; color: var(--cl-text);
        margin-bottom: 1.1rem;
    }
    .brand-icon { font-size: 1.3rem; }
    .sidebar-spacer { height: 0.75rem; }

    .status-row { display: flex; align-items: center; gap: 0.5rem; margin: 0.9rem 0 0.4rem 0; }
    .status-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
    .status-dot-on { background-color: #4E9A51; box-shadow: 0 0 0 3px rgba(78,154,81,0.22); }
    .status-dot-off { background-color: #E5584A; box-shadow: 0 0 0 3px rgba(229,88,74,0.22); }
    .status-text { font-size: 0.82rem; color: var(--cl-text-soft) !important; }
    .model-chip {
        display: inline-block; margin-top: 0.35rem; font-size: 0.78rem;
        color: var(--cl-text-soft) !important; background: var(--cl-surface-soft);
        padding: 0.15rem 0.55rem; border-radius: 999px;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 10px; border: 1px solid var(--cl-border);
        font-weight: 500; transition: all 0.15s ease;
        color: var(--cl-text); background-color: var(--cl-card-bg);
    }
    .stButton > button[kind="primary"] {
        background-color: var(--cl-accent); border-color: var(--cl-accent); color: #FFFFFF;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: var(--cl-accent-hover); border-color: var(--cl-accent-hover);
        color: #FFFFFF;
    }
    .stButton > button[kind="primary"]:disabled {
        background-color: var(--cl-surface-soft); border-color: var(--cl-border);
        color: var(--cl-text-soft); opacity: 0.7;
    }
    .stButton > button[kind="secondary"]:hover, .stButton > button:not([kind="primary"]):hover {
        border-color: var(--cl-accent); color: var(--cl-accent);
    }

    /* Hero */
    .hero { text-align: center; margin: 1.5rem 0 1.75rem 0; }
    .hero-title {
        font-size: 1.8rem; font-weight: 700; color: var(--cl-text); margin-bottom: 0.5rem;
    }
    .hero-subtitle { font-size: 0.98rem; color: var(--cl-text-soft); max-width: 560px; margin: 0 auto; }

    /* Upload card */
    .upload-card {
        background: var(--cl-card-bg); border: 1.5px dashed var(--cl-border);
        border-radius: 18px; padding: 1.6rem 1.6rem 1.1rem 1.6rem; margin-bottom: 1.5rem;
    }
    .upload-card-compact { padding: 0.9rem 1.2rem; border-style: solid; }
    .upload-card-label {
        font-size: 0.95rem; font-weight: 500; color: var(--cl-text); margin-bottom: 0.7rem;
        text-align: center;
    }

    /* File uploader internals — explicitly matched so drop-zone hints,
       the Browse button, and the uploaded-file chip always sit on a
       background that matches their text color, in either theme. */
    div[data-testid="stFileUploaderDropzone"] {
        background-color: var(--cl-surface-soft) !important;
        border-radius: 12px;
    }
    div[data-testid="stFileUploaderDropzone"] * {
        color: var(--cl-text) !important;
    }
    div[data-testid="stFileUploaderDropzone"] small,
    div[data-testid="stFileUploaderDropzoneInstructions"] small {
        color: var(--cl-text-soft) !important;
    }
    div[data-testid="stFileUploaderDropzone"] button {
        background-color: var(--cl-card-bg) !important;
        border: 1px solid var(--cl-border) !important;
        color: var(--cl-text) !important;
    }
    div[data-testid="stBaseButton-secondary"] {
        background-color: var(--cl-card-bg) !important;
        color: var(--cl-text) !important;
        border: 1px solid var(--cl-border) !important;
    }
    div[data-testid^="stFileUploaderFile"] {
        background-color: var(--cl-card-bg) !important;
        border: 1px solid var(--cl-border) !important;
        border-radius: 10px !important;
        color: var(--cl-text) !important;
    }
    div[data-testid^="stFileUploaderFile"] * { color: var(--cl-text) !important; }
    div[data-testid="stFileUploaderFileErrorMessage"] { color: #E5584A !important; }

    /* Chat bubbles */
    div[data-testid="stChatMessage"] {
        background: var(--cl-card-bg); border: 1px solid var(--cl-border);
        border-radius: 16px; padding: 0.9rem 1.1rem; margin-bottom: 1rem;
        color: var(--cl-text);
    }
    div[data-testid="stChatMessage"] * { color: var(--cl-text); }

    /* Result internals */
    .result-title { font-size: 1.25rem; font-weight: 700; color: var(--cl-text); margin-bottom: 0.6rem; }
    .result-divider { border-top: 1px solid var(--cl-border); margin: 0.9rem 0 1.1rem 0; }
    div[data-testid="stMetric"] {
        background: var(--cl-accent-soft); border-radius: 12px; padding: 0.7rem;
    }
    div[data-testid="stMetricValue"] { color: var(--cl-text) !important; }
    div[data-testid="stMetricLabel"] { color: var(--cl-text-soft) !important; }
    .keyword-chip-row { display: flex; flex-wrap: wrap; gap: 0.45rem; }
    .keyword-chip {
        background: var(--cl-accent-soft); color: var(--cl-accent-text) !important;
        border-radius: 999px; padding: 0.28rem 0.8rem; font-size: 0.85rem; font-weight: 500;
    }
    .sentiment-card {
        background: var(--cl-surface-soft); border-radius: 12px; padding: 0.9rem 1.1rem;
    }
    .sentiment-line { margin-bottom: 0.35rem; color: var(--cl-text); }

    div[data-testid="stExpander"] {
        border: 1px solid var(--cl-border); border-radius: 12px; background: var(--cl-card-bg);
    }
    .stTabs [data-baseweb="tab-list"] { gap: 0.25rem; }
    .stTabs [data-baseweb="tab"] { border-radius: 10px 10px 0 0; color: var(--cl-text); }
    .stTabs [data-baseweb="tab"] p { color: var(--cl-text) !important; }
    .stTabs [aria-selected="true"] p { color: var(--cl-accent-text) !important; }

    /* Alerts (error/info/warning/success) keep readable text on their
       own theme-provided backgrounds — only align the border radius. */
    div[data-testid="stAlert"] { border-radius: 12px; }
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
if "uploaded_name" not in st.session_state:
    st.session_state.uploaded_name = None

# ---------------------------------------------------------------------------
# Sidebar (settings only — the document lives on the main screen)
# ---------------------------------------------------------------------------
sidebar_state = render_sidebar()

if sidebar_state.new_chat_clicked:
    st.session_state.results = None
    st.session_state.document_text = None
    st.session_state.last_error = None
    st.session_state.uploaded_name = None
    st.session_state.quiz_submitted = False
    st.session_state.quiz_attempt = 0
    st.rerun()

# ---------------------------------------------------------------------------
# Main screen — upload panel (hero shown only before the first analysis)
# ---------------------------------------------------------------------------
has_results = st.session_state.results is not None

if not has_results:
    render_hero()

upload_state = render_upload_panel(compact=has_results)

# ---------------------------------------------------------------------------
# Handle "Analyze" click
# ---------------------------------------------------------------------------
if upload_state.analyze_clicked:
    st.session_state.last_error = None

    if upload_state.uploaded_file is None:
        st.session_state.last_error = "Please upload a document before analyzing."
    else:
        st.session_state.uploaded_name = upload_state.uploaded_file.name
        progress = st.progress(0, text="Reading document...")
        try:
            # Step 1: extract text (PDF / TXT), with specific, friendly errors.
            document_text = load_document(upload_state.uploaded_file)
            st.session_state.document_text = document_text
            progress.progress(25, text="Document loaded. Building LCEL chain...")

            gen_config = GenerationConfig(
                model=DEFAULT_MODEL,
                temperature=sidebar_state.temperature,
                max_new_tokens=sidebar_state.max_new_tokens,
                top_p=sidebar_state.top_p,
            )
            chain = build_analysis_chain(gen_config)
            progress.progress(45, text="Analyzing with Groq (summary, keywords, quiz...)")

            with st.spinner("Running RunnableParallel across all analysis tasks..."):
                results = chain.invoke({"document": document_text})

            progress.progress(100, text="Done!")
            st.session_state.results = results
            st.session_state.quiz_submitted = False
            st.session_state.quiz_attempt = 0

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
        except TimeoutError:
            st.session_state.last_error = "The request to the model timed out. Please try again."
        except Exception as exc:  # noqa: BLE001 - final safety net for the UI
            message = str(exc).lower()
            if "401" in message or "invalid api key" in message or "unauthorized" in message:
                st.session_state.last_error = (
                    "Invalid Groq API key. Please check your GROQ_API_KEY in .env."
                )
            elif "rate limit" in message or "429" in message:
                st.session_state.last_error = (
                    "Rate limit reached on the Groq API. Please wait and try again."
                )
            elif "connection" in message or "network" in message:
                st.session_state.last_error = (
                    "Network error while contacting the Groq API. "
                    "Please check your internet connection."
                )
            elif "decommissioned" in message or "does not exist" in message or "model_not_found" in message:
                st.session_state.last_error = (
                    f"The model '{DEFAULT_MODEL}' is unavailable on Groq right now. "
                    "It may have been renamed or decommissioned."
                )
            elif "503" in message or "overloaded" in message:
                st.session_state.last_error = (
                    "Groq's servers are currently overloaded. Please wait a moment and try again."
                )
            else:
                st.session_state.last_error = friendly_error_message(exc)
        finally:
            progress.empty()
        st.rerun()

# ---------------------------------------------------------------------------
# Error display
# ---------------------------------------------------------------------------
if st.session_state.last_error:
    st.error(f"⚠️ {st.session_state.last_error}")

# ---------------------------------------------------------------------------
# Conversation: uploaded document (user turn) + analysis (assistant turn)
# ---------------------------------------------------------------------------
if st.session_state.results:
    with st.chat_message("user", avatar="📎"):
        st.markdown(f"**{st.session_state.uploaded_name}**")
        st.caption("Uploaded for analysis")

    with st.chat_message("assistant", avatar=APP_ICON):
        render_results(st.session_state.results)
