"""Demo mode: rule-based answers used when no ANTHROPIC_API_KEY is set.

Lets anyone run `docker compose up` and try the full voice flow (speak -> follow-up -> spoken answer)
without a key. Covers three scripted paths: a crop problem, mandi prices, and PM-Kisan.
"""

from .advisor import MANDI

CROP_WORDS = {
    "onion": ["प्याज", "pyaz", "pyaj", "kanda", "कांदा", "onion"],
    "tomato": ["टमाटर", "tamatar", "tomato"],
    "potato": ["आलू", "aloo", "alu", "potato"],
    "wheat": ["गेहूं", "गेहूँ", "gehu", "gehun", "wheat"],
    "soybean": ["सोयाबीन", "soyabean", "soybean"],
    "chilli": ["मिर्च", "mirch", "chilli", "chili"],
    "cotton": ["कपास", "kapas", "cotton"],
    "gram": ["चना", "chana", "gram"],
    "mustard": ["सरसों", "sarson", "mustard"],
    "maize": ["मक्का", "makka", "maize", "corn"],
}
MANDI_WORDS = {
    "lasalgaon": ["लासलगांव", "lasalgaon", "नासिक", "nashik"],
    "azadpur": ["आज़ादपुर", "आजादपुर", "azadpur", "दिल्ली", "delhi"],
    "indore": ["इंदौर", "indore"],
    "guntur": ["गुंटूर", "guntur"],
    "kanpur": ["कानपुर", "kanpur"],
}
PRICE_WORDS = ["भाव", "दाम", "रेट", "मंडी", "कीमत", "bhav", "bhaav", "daam", "rate", "mandi", "price"]
SCHEME_WORDS = ["किसान सम्मान", "पीएम किसान", "pm kisan", "पीएम-किसान", "किस्त", "kisht", "instalment",
                "installment", "सम्मान निधि"]
PROBLEM_WORDS = ["पत्त", "पीले", "पीला", "कीड़", "कीड", "रोग", "बीमारी", "सूख", "मुड़", "मुड", "धब्ब", "सड़",
                 "patte", "peele", "keede", "rog", "bimari", "leaf", "leaves", "yellow", "pest", "disease",
                 "curl", "spots"]


def _has(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def _find(text: str, table: dict[str, list[str]]) -> str | None:
    for key, words in table.items():
        if _has(text, words):
            return key
    return None


def _result(intent, reply, key_points=None, follow_up=False, expert=False):
    return {
        "intent": intent,
        "reply": reply,
        "asking_follow_up": follow_up,
        "key_points": key_points or [],
        "see_expert": expert,
    }


def answer(history: list[dict], language: str, home_mandi: str) -> dict:
    en = language == "en-IN"
    latest = history[-1]["text"].lower()
    saathi_turns = [t for t in history if t["role"] == "saathi"]
    in_problem_flow = bool(saathi_turns) and saathi_turns[-1].get("intent") == "crop_problem" \
        and saathi_turns[-1].get("asking_follow_up")

    # 1. Mandi price
    if _has(latest, PRICE_WORDS) or (_find(latest, CROP_WORDS) and not in_problem_flow
                                     and not _has(latest, PROBLEM_WORDS)):
        crop_id = _find(latest, CROP_WORDS)
        mandi_id = _find(latest, MANDI_WORDS) or home_mandi or "lasalgaon"
        if not crop_id:
            return _result("mandi_price",
                           "Which crop's price do you want? For example onion, wheat or soybean." if en else
                           "किस फसल का भाव जानना है? जैसे प्याज, गेहूं या सोयाबीन।", follow_up=True)
        crop = MANDI["crops"][crop_id]
        mandi = MANDI["mandis"][mandi_id]
        today, yesterday = crop["prices"][mandi_id]
        diff = today - yesterday
        if en:
            trend = (f"up {diff} rupees" if diff > 0 else f"down {-diff} rupees" if diff < 0 else "unchanged")
            reply = (f"Today in {mandi['name_en']}, {crop_id} is {today} rupees per quintal. "
                     f"That is {trend} since yesterday.")
            points = [f"{crop_id.title()}: Rs {today}/quintal", f"{mandi['name_en']}", f"Yesterday: Rs {yesterday}"]
        else:
            trend = (f"कल से {diff} रुपये ज़्यादा" if diff > 0 else f"कल से {-diff} रुपये कम" if diff < 0
                     else "कल जितना ही")
            reply = (f"आज {mandi['name_hi']} मंडी में {crop['name_hi']} का भाव {today} रुपये प्रति क्विंटल है। "
                     f"यह {trend} है।")
            points = [f"{crop['name_hi']}: ₹{today}/क्विंटल", mandi["name_hi"], f"कल: ₹{yesterday}"]
        return _result("mandi_price", reply, points)

    # 2. PM-Kisan
    if _has(latest, SCHEME_WORDS):
        if en:
            return _result("scheme",
                           "The most common reason the PM-Kisan instalment stops is that e-KYC is not done, or "
                           "Aadhaar is not linked to your bank account. Check your status on the PM-Kisan "
                           "website, or go to your nearest Common Service Centre with Aadhaar and your bank "
                           "passbook. The helpline is 155261.",
                           ["Do e-KYC (CSC or pmkisan.gov.in)", "Link Aadhaar with bank account",
                            "Carry Aadhaar + passbook", "Helpline: 155261"])
        return _result("scheme",
                       "पीएम किसान की किस्त अक्सर इसलिए रुकती है क्योंकि ई-केवाईसी नहीं हुई, या आधार बैंक खाते से "
                       "जुड़ा नहीं है। नज़दीकी जन सेवा केंद्र पर आधार कार्ड और बैंक पासबुक लेकर जाइए, वहां ई-केवाईसी "
                       "हो जाएगी। हेल्पलाइन नंबर है एक पांच पांच दो छह एक।",
                       ["ई-केवाईसी कराएं (जन सेवा केंद्र)", "आधार को बैंक खाते से जोड़ें",
                        "साथ ले जाएं: आधार + पासबुक", "हेल्पलाइन: 155261"])

    # 3. Crop problem: one follow-up, then an answer
    if _has(latest, PROBLEM_WORDS) or in_problem_flow:
        if not in_problem_flow:
            crop_id = _find(latest, CROP_WORDS)
            if crop_id:
                crop_name = crop_id if en else MANDI["crops"][crop_id]["name_hi"]
                return _result("crop_problem",
                               f"How many days have you seen this in the {crop_name}? Are there small white "
                               f"insects under the leaves?" if en else
                               f"{crop_name} में यह कितने दिनों से दिख रहा है? क्या पत्तों के नीचे छोटे सफ़ेद "
                               f"कीड़े भी दिखते हैं?", follow_up=True)
            return _result("crop_problem",
                           "Which crop is this in, and since how many days have you seen it? Are there small "
                           "white insects under the leaves?" if en else
                           "यह किस फसल में है, और कितने दिनों से दिख रहा है? क्या पत्तों के नीचे छोटे सफ़ेद कीड़े "
                           "भी दिखते हैं?", follow_up=True)
        if en:
            return _result("crop_problem",
                           "This looks like leaf curl virus, spread by whitefly. Pull out and destroy the "
                           "badly curled plants. Put yellow sticky traps in the field, about fifteen per "
                           "acre. Spray neem oil, five millilitres per litre of water, in the evening. If it "
                           "keeps spreading, call the Kisan Call Centre for the right medicine.",
                           ["Remove badly curled plants", "Yellow sticky traps: 15/acre",
                            "Neem oil 5 ml per litre, evening spray", "Spreading? Call 1800-180-1551"],
                           expert=True)
        return _result("crop_problem",
                       "यह पत्ता मोड़क वायरस लगता है, जो सफ़ेद मक्खी से फैलता है। ज़्यादा मुड़े हुए पौधे उखाड़ कर "
                       "नष्ट कर दीजिए। खेत में पीले चिपचिपे ट्रैप लगाइए, एक एकड़ में करीब पंद्रह। शाम को नीम का "
                       "तेल, पांच मिलीलीटर एक लीटर पानी में मिलाकर छिड़किए। अगर फिर भी फैले, तो किसान कॉल सेंटर "
                       "पर फ़ोन करके सही दवा पूछिए।",
                       ["मुड़े पौधे उखाड़ कर नष्ट करें", "पीले चिपचिपे ट्रैप: 15 प्रति एकड़",
                        "नीम तेल 5 मिली/लीटर, शाम को छिड़काव", "फैले तो कॉल करें: 1800-180-1551"],
                       expert=True)

    # 4. Anything else
    if en:
        return _result("unclear",
                       "Demo mode can answer three things: a crop problem like yellow curling leaves, today's "
                       "mandi price, or PM-Kisan instalments. Set an API key for full answers.")
    return _result("unclear",
                   "डेमो मोड में मैं तीन बातें बता सकता हूं: फसल की बीमारी जैसे पत्ते पीले होकर मुड़ना, आज का "
                   "मंडी भाव, या पीएम किसान की किस्त। पूरा जवाब पाने के लिए API की सेट करें।")
