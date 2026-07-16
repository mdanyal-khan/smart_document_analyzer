# 📄 Smart Document Analyzer

An interactive Streamlit app that uses **LangChain Expression Language (LCEL)**
to analyze uploaded documents (PDF or TXT) with a Hugging Face model —
generating a summary, key points, keywords, a title, sentiment analysis,
and an auto-scored quiz, all in a single composed `Runnable` pipeline.

This project was built as a portfolio piece for a Generative AI internship,
with an emphasis on demonstrating idiomatic, modern LCEL usage rather than
older `LLMChain`-style APIs.

---

## ✨ Features

- **Multi-format upload**: PDF and TXT support with robust text extraction.
- **One-pass parallel analysis**: summary, key points, keywords, title,
  sentiment, and a 5-question quiz are generated concurrently via
  `RunnableParallel`.
- **Interactive quiz**: multiple-choice questions with instant, self-scored
  feedback right in the UI.
- **Live-configurable model**: switch models, temperature, max tokens, and
  top-p from the sidebar without touching code.
- **Document statistics**: word count, character count, and estimated
  reading time, computed with `RunnableAssign`.
- **Graceful error handling**: invalid files, empty files, unsupported
  formats, network failures, bad API keys, and model timeouts all show a
  friendly message instead of a crash.
- **Download & session state**: download the generated summary as a `.txt`
  file; results persist across reruns until cleared.

---

## 🏗️ Architecture

```
project/
├── app.py               # Streamlit entry point / orchestration only
├── config.py            # Model + generation defaults, constants
├── chains.py             # All LCEL Runnable wiring
├── prompts.py            # PromptTemplate / ChatPromptTemplate definitions
├── parser.py              # Output parsing (JSON quiz, keywords, sentiment)
├── document_loader.py     # PDF / TXT text extraction + custom exceptions
├── utils.py               # Text stats, truncation, error formatting
├── components/
│   ├── sidebar.py         # Sidebar UI (upload, model settings, controls)
│   └── results.py         # Results UI (expanders, quiz, download button)
├── requirements.txt
├── .env.example
└── .gitignore
```

Each module has one job. `app.py` never builds prompts or parses JSON
directly — it calls into `chains.py` and `components/` so the file stays
readable as a top-level "wire everything together" script.

### Data flow

```
Upload → document_loader.load_document()
       → chains.build_analysis_chain()
           1. RunnablePassthrough.assign  -> truncate for LLM, keep raw text
           2. RunnableParallel            -> summary / key_points / keywords
                                              / title / sentiment / quiz
           3. RunnablePassthrough.assign  -> add "stats" (RunnableAssign)
       → components.results.render_results()
```

---

## 🧩 Runnable Concepts Used

| Concept                | Where                                                              |
|-------------------------|--------------------------------------------------------------------|
| `PromptTemplate`         | `prompts.py` — summary, key points, keywords, title, sentiment    |
| `ChatPromptTemplate`     | `prompts.py` — quiz generation (system + human messages)          |
| `RunnableLambda`         | `chains.py` — truncation, JSON parsing, keyword/sentiment parsing |
| `RunnableParallel`       | `chains.py` — all 6 analysis tasks run concurrently                |
| `RunnablePassthrough`    | `chains.py` — carries the untruncated document through the chain  |
| `RunnableAssign`         | `chains.py` — via `RunnablePassthrough.assign(...)` for stats      |
| `StrOutputParser`        | `chains.py` — every text-generating branch                        |
| LCEL `|` chaining        | `chains.py` — the entire pipeline is built with `|`                |

---

## 🚀 Installation

### 1. Clone / download the project

```bash
git clone <your-repo-url>
cd project
```

### 2. Create a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get a Hugging Face API token

1. Create a free account at [huggingface.co](https://huggingface.co).
2. Go to **Settings → Access Tokens**.
3. Click **New token**, choose the **Read** role, and copy it.

### 5. Configure environment variables

```bash
cp .env.example .env
```

Then open `.env` and paste your token:

```
HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 6. Run the application

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`.

---

## 🖼️ Screenshots

> _Add screenshots of the app here after running it locally._

- `assets/screenshot-upload.png` — sidebar with upload + settings
- `assets/screenshot-results.png` — summary, key points, and stats
- `assets/screenshot-quiz.png` — interactive quiz with scoring

---

## 🔮 Future Improvements

- Add DOCX and Markdown file support.
- Stream tokens live into the UI instead of waiting for full completion.
- Add multi-document comparison mode.
- Cache chain results per-document hash to avoid recomputation.
- Add unit tests for `parser.py` and `document_loader.py`.
- Support local models via `llama-cpp-python` as an offline fallback.

---

## 📜 License

This project is released under the MIT License. See `LICENSE` for details.
