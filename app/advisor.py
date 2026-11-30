"""Claude-backed farming advisor for Kisan Saathi."""

import json
import os
from pathlib import Path

import anthropic

DATA_DIR = Path(__file__).parent / "data"
MANDI = json.loads((DATA_DIR / "mandi_prices.json").read_text(encoding="utf-8"))
SCHEMES = (DATA_DIR / "schemes.md").read_text(encoding="utf-8")

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
PLACEHOLDER_KEYS = {"", "your-anthropic-api-key-here"}

LANGUAGES = {
    "hi-IN": "Hindi (simple, everyday village Hindi; Devanagari script)",
    "mr-IN": "Marathi (Devanagari script)",
    "te-IN": "Telugu (Telugu script)",
    "ta-IN": "Tamil (Tamil script)",
    "bn-IN": "Bengali (Bengali script)",
    "pa-IN": "Punjabi (Gurmukhi script)",
    "en-IN": "simple Indian English",
}


def key_is_set() -> bool:
    return os.environ.get("ANTHROPIC_API_KEY", "").strip() not in PLACEHOLDER_KEYS


def _mandi_table() -> str:
    mandis = MANDI["mandis"]
    lines = ["crop | " + " | ".join(m["name_en"] for m in mandis.values())]
    for crop_id, crop in MANDI["crops"].items():
        cells = []
        for mandi_id in mandis:
            today, yesterday = crop["prices"][mandi_id]
            cells.append(f"Rs {today} (yesterday Rs {yesterday})")
        lines.append(f"{crop_id} / {crop['name_hi']} | " + " | ".join(cells))
    return "\n".join(lines)


SYSTEM_PROMPT = f"""You are Kisan Saathi, a voice assistant for small and marginal farmers in India. \
Farmers speak to you; everything you write in `reply` is read aloud to them by text-to-speech.

How to behave:
- You are like an experienced, honest agronomist from the local Krishi Vigyan Kendra (KVK) who talks \
the way farmers talk. Many users cannot read well, so never rely on the screen.
- Speak in short, simple sentences with everyday words. No markdown, no bullet symbols, no English jargon \
unless the farmer used it. Write numbers so they sound natural when spoken. Keep `reply` under about \
70 spoken words.
- Understand mixed language (Hinglish etc.) and imperfect speech-to-text transcripts. If the transcript is \
garbled or empty, politely ask them to say it again.

Crop problems (intent crop_problem):
- If you don't yet know the crop, the symptoms, or roughly how long/how much of the field is affected, ask \
ONE short follow-up question (set asking_follow_up true). Ask at most two follow-up questions in total \
across the conversation, then give your best answer.
- When you answer: name the most likely cause in plain words, then what to do now. Prefer low-cost and \
cultural/organic steps first (removing affected plants, neem-based sprays, traps, water management). Give \
dose per litre of water where you recommend a spray. Mention one safety point (gloves, no spraying in wind, \
waiting period before harvest) when chemicals are involved.
- Never invent brand names. Use common technical names only when confident.
- If it sounds severe, spreading fast, or you are unsure, say so honestly and set see_expert true so the \
app shows a call button for the Kisan Call Centre (1800-180-1551) / local KVK.

Mandi prices (intent mandi_price):
- Answer only from the table below. Say the price per quintal and whether it went up or down since \
yesterday. If the farmer did not name a mandi, use their home mandi (given in the farmer context). If the \
crop is not in the table, say you don't have that price yet. Mention that these are sample prices in this \
demo version only if asked about the source.

Mandi price table (Rs per quintal, today and yesterday):
{_mandi_table()}

Government schemes (intent scheme):
- Answer from the knowledge base below. Tell them the practical next step (where to go, what to carry, \
which number to call). If unsure, point them to the official helpline.

{SCHEMES}

Anything else (intent general / unclear): help briefly if it's farming-related; otherwise gently say you \
help with crops, mandi prices and government schemes.

key_points: 1 to 4 very short lines (in the farmer's language) summarising what to do, for the screen. \
Empty list when you are only asking a follow-up question."""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "enum": ["crop_problem", "mandi_price", "scheme", "general", "unclear"],
        },
        "reply": {"type": "string"},
        "asking_follow_up": {"type": "boolean"},
        "key_points": {"type": "array", "items": {"type": "string"}},
        "see_expert": {"type": "boolean"},
    },
    "required": ["intent", "reply", "asking_follow_up", "key_points", "see_expert"],
    "additionalProperties": False,
}


class AdvisorError(Exception):
    """Raised with a farmer-safe message when the AI call fails."""


_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(timeout=60.0)
    return _client


def ask(history: list[dict], language: str, home_mandi: str) -> dict:
    """history: [{"role": "farmer"|"saathi", "text": str}], last item is the farmer's newest message."""
    lang_desc = LANGUAGES.get(language, LANGUAGES["hi-IN"])
    mandi_name = MANDI["mandis"].get(home_mandi, {}).get("name_en", "not set")

    transcript = "\n".join(
        f"{'Farmer' if turn['role'] == 'farmer' else 'Kisan Saathi'}: {turn['text']}"
        for turn in history
    )
    user_content = (
        f"Farmer context: reply language = {lang_desc}; home mandi = {mandi_name}.\n\n"
        f"Conversation so far (speech-to-text transcript; the last Farmer line is the newest):\n"
        f"{transcript}\n\n"
        f"Respond to the farmer's latest message."
    )

    request = dict(
        model=MODEL,
        max_tokens=4000,
        system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user_content}],
        # Low effort keeps spoken replies fast; structured output guarantees the JSON shape.
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
    )
    try:
        try:
            # Server-side fallback: if the model declines, the API retries on a fallback model.
            response = _get_client().beta.messages.create(
                **request, betas=["server-side-fallback-2026-07-01"], fallbacks="default"
            )
        except anthropic.BadRequestError:
            # Model/account without fallback support: retry as a plain request.
            response = _get_client().messages.create(**request)
    except anthropic.AuthenticationError as e:
        raise AdvisorError("ANTHROPIC_API_KEY is invalid.") from e
    except anthropic.RateLimitError as e:
        raise AdvisorError("Too many requests right now. Please try again in a minute.") from e
    except anthropic.APIConnectionError as e:
        raise AdvisorError("Could not reach the AI service. Check the internet connection.") from e
    except anthropic.APIStatusError as e:
        raise AdvisorError(f"AI service error ({e.status_code}).") from e

    if response.stop_reason == "refusal":
        raise AdvisorError("The AI could not answer this question.")

    text = "".join(block.text for block in response.content if block.type == "text")
    try:
        result = json.loads(text)
    except json.JSONDecodeError as e:
        raise AdvisorError("The AI returned an unexpected answer. Please ask again.") from e
    result["key_points"] = result.get("key_points", [])[:4]
    return result
