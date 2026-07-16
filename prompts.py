"""
prompts.py
----------
All prompt templates used by the application live here, separated
from chain-wiring logic (chains.py) so that prompt engineering can be
iterated on independently.

Each prompt instructs the model to:
  1. Rely only on the supplied document text (avoid hallucination).
  2. Explicitly say when information is unavailable, rather than
     inventing an answer.
"""

from langchain_core.prompts import ChatPromptTemplate, PromptTemplate

# A shared instruction appended to every task so the model consistently
# grounds its answers in the provided text instead of fabricating facts.
_GROUNDING_RULE = (
    "Base your answer strictly on the DOCUMENT text provided below. "
    "Do not invent facts, names, or figures that are not present in the "
    "document. If the document does not contain enough information to "
    "complete the task, explicitly say so instead of guessing."
)

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
summary_prompt: PromptTemplate = PromptTemplate.from_template(
    f"""You are a professional technical writer creating concise document summaries.

{_GROUNDING_RULE}

Write a clear, well-structured summary of the document below in 4-6 sentences.
Focus on the main purpose, key arguments, and conclusions.

DOCUMENT:
{{document}}

SUMMARY:"""
)

# ---------------------------------------------------------------------------
# Key points
# ---------------------------------------------------------------------------
key_points_prompt: PromptTemplate = PromptTemplate.from_template(
    f"""You are an analyst extracting the most important takeaways from a document.

{_GROUNDING_RULE}

List the 5-8 most important key points from the document as a bulleted list
(use "- " for each bullet). Each bullet should be a single, clear sentence.

DOCUMENT:
{{document}}

KEY POINTS:"""
)

# ---------------------------------------------------------------------------
# Keyword extraction
# ---------------------------------------------------------------------------
keywords_prompt: PromptTemplate = PromptTemplate.from_template(
    f"""You are an NLP specialist performing keyword extraction.

{_GROUNDING_RULE}

Extract the 8-12 most relevant keywords or key phrases from the document.
Return them as a single comma-separated line, ordered by importance.
Do not include any explanation, only the comma-separated list.

DOCUMENT:
{{document}}

KEYWORDS:"""
)

# ---------------------------------------------------------------------------
# Title generation
# ---------------------------------------------------------------------------
title_prompt: PromptTemplate = PromptTemplate.from_template(
    f"""You are an editor writing a concise, descriptive title for a document.

{_GROUNDING_RULE}

Generate a single short title (maximum 12 words) that best represents the
document's content. Return only the title text, with no quotation marks,
labels, or additional commentary.

DOCUMENT:
{{document}}

TITLE:"""
)

# ---------------------------------------------------------------------------
# Sentiment analysis
# ---------------------------------------------------------------------------
sentiment_prompt: PromptTemplate = PromptTemplate.from_template(
    f"""You are a sentiment-analysis expert.

{_GROUNDING_RULE}

Analyze the overall tone and sentiment of the document. Respond in exactly
this format, with no extra commentary:

Sentiment: <Positive | Negative | Neutral | Mixed>
Confidence: <High | Medium | Low>
Explanation: <one sentence justifying the classification>

DOCUMENT:
{{document}}

RESPONSE:"""
)

# ---------------------------------------------------------------------------
# Quiz generation (uses a chat-style prompt to demonstrate ChatPromptTemplate)
# ---------------------------------------------------------------------------
quiz_prompt: ChatPromptTemplate = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an instructional designer who writes fair, unambiguous "
            "quiz questions strictly grounded in a supplied document. "
            + _GROUNDING_RULE,
        ),
        (
            "human",
            """Create exactly 5 multiple-choice quiz questions based on the document below.

Return ONLY valid JSON (no markdown fences, no commentary) matching this schema:
{{{{
  "questions": [
    {{{{
      "question": "string",
      "options": {{{{"A": "string", "B": "string", "C": "string", "D": "string"}}}},
      "correct_answer": "A" | "B" | "C" | "D",
      "explanation": "string"
    }}}}
  ]
}}}}

DOCUMENT:
{document}""",
        ),
    ]
)
