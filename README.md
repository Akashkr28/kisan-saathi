# 🌾 Kisan Saathi (किसान साथी)

**A voice-first farming advisor for India's small farmers.** A farmer taps one button and speaks in their own language, for example *"मेरे टमाटर के पत्ते पीले होकर मुड़ रहे हैं, क्या करूं?"*. Kisan Saathi asks a short follow-up question the way a good agronomist would, then **speaks back** the likely cause and what to do, in simple words.

Built for **Build for Bharat · Round 2**, theme: *Livelihoods and small business*.

## The problem

India has around 14 crore farming households, and most farm less than two hectares. When pests hit or prices swing, farmers need an answer the same day. Today they usually depend on the pesticide seller, a neighbour's guess, or a busy helpline. Existing agri apps are text-heavy, mostly in English or formal Hindi, and assume the user reads comfortably. For many farmers, speaking is the only interface that works.

## The core flow (works end to end)

1. **Speak:** tap the mic and ask in Hindi, Marathi, Telugu, Tamil, Bengali, Punjabi or English.
2. **Follow-up:** for crop problems, Saathi asks one or two short questions (crop, how long, insects?) by voice. The mic re-opens automatically, so the conversation stays hands-free.
3. **Spoken answer:** the likely cause, low-cost steps first, the dose per litre, and a safety note. It is read aloud, with 🔊 *repeat* and 🐢 *slow* buttons and a short checklist on screen.
4. **Escalate:** if the problem is severe or uncertain, a 📞 tap-to-call button for the Kisan Call Centre (1800-180-1551) appears.

Saathi also answers **mandi prices** ("आज प्याज का भाव क्या है?") and **government scheme questions** ("पीएम किसान की किस्त क्यों नहीं आई?").

## Run it

Requires Docker with Compose v2.24 or later.

```bash
docker compose up --build
```

Open **http://localhost:8000** in **Google Chrome** (desktop or Android). Allow microphone access when asked.

### Demo mode vs. AI mode

| | Without `.env` / key | With `ANTHROPIC_API_KEY` |
|---|---|---|
| Starts with `docker compose up` | ✅ | ✅ |
| Badge in header | `DEMO` | `AI` |
| Answers | Scripted: tomato leaf-curl flow (with follow-up), mandi prices for 10 crops × 5 mandis, PM-Kisan | Claude reasons over any crop problem, mandi or scheme question |
| Languages | Hindi, English | Hindi, Marathi, Telugu, Tamil, Bengali, Punjabi, English |

To enable AI mode:

```bash
cp .env.example .env   # then put your real key in .env
docker compose up --build
```

### Environment variables

All of these are listed in [`.env.example`](.env.example).

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | No | – | Claude API key. If unset, the app runs in demo mode. |
| `CLAUDE_MODEL` | No | `claude-opus-5-5` | Claude model used for answers. |

## How it works

```
 Farmer speaks ──► Browser SpeechRecognition (hi-IN, mr-IN, …) ──► transcript
                                                                      │
                                                         POST /api/ask │ (conversation so far,
                                                                      ▼  language, home mandi)
                                                         FastAPI server
                                                     ┌──────────┴──────────┐
                                               key set?                 no key
                                                     ▼                     ▼
                                   Claude (structured JSON:          demo.py
                                   intent, reply, follow-up?,        (rule-based)
                                   key points, see_expert)
                                   + mandi table + scheme KB
                                                     └──────────┬──────────┘
                                                                ▼
 Farmer hears answer ◄── Browser speechSynthesis (same language) ◄── reply
```

- **Frontend** (`app/static/`): plain HTML/CSS/JS with no build step. It is mobile-first, uses large touch targets and high contrast for outdoor use, and works on low-end Android Chrome.
- **Backend** (`app/main.py`, `app/advisor.py`): FastAPI. Claude is called with a system prompt that sets the persona (an honest KVK agronomist), the rules (spoken style, at most 2 follow-ups, low-cost steps first, no brand names, escalate when unsure) and the grounding data. It returns **structured output** (a JSON schema), so the UI always gets the reply, key points and flags in the same shape.
- **Data** (`app/data/`): `mandi_prices.json` holds **sample** prices (clearly marked as such; production would use the data.gov.in Agmarknet API), and `schemes.md` is a short knowledge base on PM-KISAN, PMFBY and KCC.

## Project structure

```
app/
  main.py            FastAPI app: /api/status, /api/ask, static files
  advisor.py         Claude prompt, schema and call
  demo.py            Rule-based demo answers (no key needed)
  data/              Sample mandi prices + scheme knowledge base
  static/            index.html, style.css, app.js (voice UI)
Dockerfile
docker-compose.yml
.env.example
```

## Limitations (prototype)

- Voice input uses the browser's Web Speech API, so it needs Chrome and an internet connection. Production would use an Indic speech model (e.g. AI4Bharat / Bhashini) and an IVR line for feature phones.
- Mandi prices are sample data.
- Advice is guidance, not a replacement for the local Krishi Vigyan Kendra. The app escalates to experts when it is unsure.
