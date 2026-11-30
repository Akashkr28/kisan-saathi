# Kisan Saathi: pitch deck content (8 slides)

Brief requirement: a PDF covering **the problem, your users, what it depends on, and your launch plan**.

---

## Slide 1: Title
**Kisan Saathi (किसान साथी)**
A voice-first farming advisor for India's small farmers. Ask in your own language and hear the answer.
Build for Bharat · Round 2 · Theme: Livelihoods and small business
*Akash Kumar Singh*

---

## Slide 2: The problem
- About 14 crore farming households, most farming **under 2 hectares**.
- When a pest hits or prices swing, the farmer needs an answer **today**. Today's sources:
  - the pesticide seller, who profits from selling more
  - a neighbour's guess
  - a helpline that's often busy
- Agri apps are **text-heavy**, mostly in English or formal Hindi, and assume the user reads comfortably.
- Result: wrong or excess spraying, crop loss caught late, and selling at a poor price.

---

## Slide 3: Our users
**Ramesh, 52, tomato farmer near Nashik.** He has 1.5 acres and a basic Android phone, speaks Marathi and Hindi, and reads slowly.
- Needs: "What is wrong with my crop and what do I do *now*?", "Where do I get the best price today?"
- Also: older farmers, women farmers, first-time smartphone users. These are the people text apps leave out.

**Why voice:** it needs no literacy and no typing, and the farmer's hands are free in the field. A farmer can describe a problem in 20 seconds that they could never type.

---

## Slide 4: The solution, one core flow
1. 🎤 **Tap and speak:** "मेरे टमाटर के पत्ते पीले होकर मुड़ रहे हैं"
2. ❓ **Saathi asks a follow-up by voice:** "कितने दिनों से? पत्तों के नीचे सफ़ेद कीड़े?" The mic re-opens automatically.
3. 🔊 **Spoken answer:** likely cause, low-cost steps first, dose per litre and a safety note. 🔁 Repeat and 🐢 slow buttons, plus a 4-line checklist on screen.
4. 📞 **Escalate:** if severe or uncertain, a one-tap call to the Kisan Call Centre.

It also answers mandi prices and scheme questions (PM-KISAN, crop insurance, KCC).
*(Add 2–3 phone screenshots here.)*

---

## Slide 5: How it works
Voice in (browser speech recognition, 7 Indian languages) → FastAPI backend → **Claude** (agronomist persona, structured JSON output: reply, follow-up flag, key points, escalate flag), grounded in mandi price data and a scheme knowledge base → voice out (text-to-speech in the same language).

- Prompt rules: at most 2 follow-ups, low-cost and organic steps first, **no brand names**, honest escalation when unsure.
- Runs with `docker compose up`. Demo mode works without any API key.

---

## Slide 6: What it depends on
| Dependency | Prototype | Production |
|---|---|---|
| Speech-to-text / text-to-speech | Browser Web Speech API (Chrome) | Indic models (AI4Bharat / Bhashini), offline-friendly |
| Reasoning | Claude API | Claude + an agronomy knowledge base checked by experts |
| Mandi prices | Sample data | data.gov.in Agmarknet API |
| Schemes | Small curated KB | Official scheme portals, refreshed regularly |
| Reach | Smartphone web app | + **IVR phone line** for feature phones; WhatsApp voice notes |
| Trust | Escalation button | KVK expert review of answers; feedback loop |

**Key risks:** wrong advice (mitigated by expert review, conservative prompts and escalation), dialect speech recognition accuracy, and connectivity.

---

## Slide 7: Launch plan
1. **Month 1, pilot:** 50–100 farmers in 3–4 villages in one district, with one Krishi Vigyan Kendra expert reviewing answers weekly.
2. **Months 2–3, harden:** Indic speech models, real Agmarknet prices, IVR line, local crop calendars.
3. **Months 4–6, scale through partners:** FPOs (farmer producer organisations), KVKs and agri-input cooperatives onboard farmers in person; promote through WhatsApp groups.
4. **Sustainability:** free for farmers; funded by FPO/state agriculture department partnerships and CSR.

---

## Slide 8: How we'll know it works
- **Usage:** weekly active farmers; repeat use after month 1.
- **Answer quality:** 85%+ of crop advice rated correct and safe by the KVK expert.
- **Understanding:** the farmer can repeat back what to do after one listen.
- **Money:** pesticide spend and crop loss vs. a comparison group; sale price vs. the district average.

**Ask:** pilot partners (FPO / KVK) and access to Bhashini speech APIs.

*GitHub: <repo link> · Demo video: <YouTube link>*
