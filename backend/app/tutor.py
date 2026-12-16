"""Panda tutor engine.

Two clearly separated paths:
1. LLM adapter — used only when LLM_API_KEY is configured (provider-agnostic,
   OpenAI-compatible chat completions). Failures fall back honestly.
2. Built-in rule-based tutor — a real, deterministic conversation engine that
   works with zero credentials. It is labelled "Tutor engine" in the UI, never
   passed off as a large AI model.

Panda never shames the learner. Corrections are gentle, explained simply, and
presented as guidance — never as a perfect pronunciation/language assessment.
"""
import re

from .config import settings

FALLBACK_NOTE = (
    "Running on the built-in tutor engine. Configure LLM_API_KEY to enable the "
    "full AI model — this engine is rule-based, not a large language model."
)

# --- Gentle correction rules ------------------------------------------------
CORRECTIONS: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"\bi am agree\b", re.I), "I agree", 'Use "I agree" — no "am" before "agree".'),
    (re.compile(r"\bexplain me\b", re.I), "explain to me", 'We say "explain to me" in English.'),
    (re.compile(r"\bdiscuss about\b", re.I), "discuss", '"Discuss" already includes "about".'),
    (re.compile(r"\bhe don't\b", re.I), "he doesn't", 'Third person singular uses "doesn\'t".'),
    (re.compile(r"\bshe don't\b", re.I), "she doesn't", 'Third person singular uses "doesn\'t".'),
    (re.compile(r"\bi didn't went\b", re.I), "I didn't go", '"didn\'t" is followed by the base verb.'),
    (re.compile(r"\bmore better\b", re.I), "better", '"Better" is already comparative — drop "more".'),
    (re.compile(r"\bi am go\b", re.I), "I go", 'Present simple: "I go", not "I am go".'),
    (re.compile(r"\bi have (\d+) years\b", re.I), r"I am \1 years old", 'Age uses "I am ... years old".'),
    (re.compile(r"\bmyself (\w+)\b", re.I), r"My name is \1", 'Introduce yourself with "My name is ...".'),
    (re.compile(r"\bi am from (\w+)\b", re.I), r"I am from \1", None),  # correct already
    (re.compile(r"\bi am happy\b", re.I), "I am happy", None),
]

HINDI_GLOSS = {
    "hello": "नमस्ते",
    "thank": "धन्यवाद",
    "sorry": "माफ़ कीजिए",
    "good morning": "सुप्रभात",
    "water": "पानी",
    "friend": "दोस्त",
    "teacher": "शिक्षक",
    "help": "मदद",
}

FOLLOW_UPS_BEGINNER = [
    "Nice! Can you say one more sentence?",
    "Good try! What else can you tell me?",
    "Well done! Now answer with a full sentence.",
    "Great! Do you want to practice another word?",
]
FOLLOW_UPS_INTERMEDIATE = [
    "Interesting! Can you add a reason why?",
    "Good. Now try using a linking word like 'because' or 'so'.",
    "Nice answer! How would you say that in a longer sentence?",
    "Tell me a little more detail about that.",
]
FOLLOW_UPS_ADVANCED = [
    "Good point. What is the strongest counter-argument to your view?",
    "Can you rephrase that more formally, as you would in a meeting?",
    "Expand on that — include an example and a consequence.",
    "How would your answer change in a professional vs. casual context?",
]

ROLEPLAY_LINES: dict[str, list[str]] = {
    "restaurant": [
        "Good evening! Welcome to our restaurant. Are you ready to order?",
        "Excellent choice. Would you like something to drink with that?",
        "Great. Anything else for you today?",
        "Your meal will be ready shortly. Is there anything I can get you meanwhile?",
    ],
    "airport": [
        "Good morning. May I see your passport and ticket please?",
        "Thank you. Are you checking any bags today?",
        "Here is your boarding pass. Your gate is B12, boarding starts at 10:30.",
        "Do you have any questions about your flight?",
    ],
    "hospital": [
        "Hello, please have a seat. What brings you in today?",
        "I see. How long have you had these symptoms?",
        "Okay, let's check a few things. Any fever or pain?",
        "Thank you. The doctor will see you in a few minutes.",
    ],
    "interview": [
        "Thanks for joining us today. Please, tell me about yourself.",
        "Why are you interested in this role?",
        "Can you describe a challenge you solved at work or school?",
        "What questions do you have for me?",
    ],
    "shopping": [
        "Hi! Welcome to our store. Can I help you find something?",
        "That item is on the second shelf. Would you like to try it?",
        "It costs 499 rupees. Would you like a bag?",
        "Thank you for shopping with us! Come again soon.",
    ],
    "doctor": [
        "Hello! What seems to be the problem today?",
        "I understand. On a scale of one to ten, how bad is the pain?",
        "Any other symptoms — cough, fever, or tiredness?",
        "Alright, I'll write a prescription for you.",
    ],
    "directions": [
        "Excuse me, you look lost. Do you need help?",
        "Go straight for two blocks, then turn left at the traffic light.",
        "The bank is next to the pharmacy — you can't miss it.",
        "Would you like me to repeat that more slowly?",
    ],
}


def _find_corrections(text: str) -> list[dict]:
    found = []
    for pattern, replacement, why in CORRECTIONS:
        m = pattern.search(text)
        if m:
            wrong = m.group(0)
            right = pattern.sub(replacement, wrong)
            if wrong.lower() != right.lower():
                found.append({"wrong": wrong, "right": right, "why": why or "Small grammar fix."})
    # Capitalise first letter / standalone "i"
    if re.search(r"(^|\s)i(\s|$)", text):
        fixed = re.sub(r"(^|\s)i(\s|$)", lambda m: f"{m.group(1)}I{m.group(2)}", text)
        found.append({"wrong": "i", "right": "I", "why": 'The word "I" is always capital.'})
    return found[:3]


def _has_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


def tutor_reply(user_text: str, mode: str = "beginner", learner_name: str = "",
                history: list[dict] | None = None, scenario: str = "") -> dict:
    """Deterministic, level-aware tutor response. Returns reply + gentle feedback."""
    text = user_text.strip()
    low = text.lower()
    corrections = _find_corrections(text)
    hint_hi = None
    reply = ""

    if scenario and scenario in ROLEPLAY_LINES:
        lines = ROLEPLAY_LINES[scenario]
        # Respond in-role; pick a line based on how much has been said
        idx = min(len(history or []) // 2, len(lines) - 1)
        reply = lines[idx]
        if corrections:
            reply = f'(Gentle note: "{corrections[0]["right"]}" is better.) ' + reply
        return {"reply": reply, "corrections": corrections, "hint_hi": None,
                "source": "tutor", "note": FALLBACK_NOTE}

    if _has_devanagari(text):
        reply = ("आप हिंदी में लिख सकते हैं — मैं समझ गया! Now try the same idea in a simple "
                 "English sentence. For example: \"I want to learn English.\"")
        return {"reply": reply, "corrections": corrections, "hint_hi": None,
                "source": "tutor", "note": FALLBACK_NOTE}

    # --- Greetings ---------------------------------------------------------
    if re.search(r"^(hi|hello|hey|hola|namaste)\b", low):
        name = f", {learner_name}" if learner_name else ""
        reply = f"Hello{name}! I'm Panda, your English teacher 🐼 What did you do today? "
        if mode == "beginner":
            reply += "Try: \"Today I ...\""
            hint_hi = "आज मैंने ... किया"
        return {"reply": reply, "corrections": corrections, "hint_hi": hint_hi,
                "source": "tutor", "note": FALLBACK_NOTE}

    if re.search(r"how are you", low):
        reply = "I'm doing great, thank you for asking! How was your day? "
        if mode == "beginner":
            reply += "Answer: \"My day was good.\""
        elif mode == "advanced":
            reply += "Tell me one thing that made today memorable."
        return {"reply": reply, "corrections": corrections, "hint_hi": hint_hi,
                "source": "tutor", "note": FALLBACK_NOTE}

    if re.search(r"what is your name|who are you", low):
        reply = ("I'm Panda — your patient English teacher and conversation partner. "
                 f"And what's your name? Say: \"My name is ...\"")
        return {"reply": reply, "corrections": corrections, "hint_hi": hint_hi,
                "source": "tutor", "note": FALLBACK_NOTE}

    m = re.search(r"my name is ([a-z ]+)", low)
    if m:
        who = text[text.lower().find("my name is") + 11:].strip().rstrip(".")
        return {"reply": f"Nice to meet you, {who}! 😊 What would you like to practice today — "
                         "words, sentences, or speaking?",
                "corrections": corrections, "hint_hi": None, "source": "tutor", "note": FALLBACK_NOTE}

    m = re.search(r"i (?:am|'m) (good|fine|great|happy|tired|sad|ok|okay|bad)\b", low)
    if m:
        feeling = m.group(1)
        ups = {"good": "That's wonderful!", "great": "Awesome!", "happy": "I'm glad to hear that!",
               "fine": "Good to hear!", "ok": "Alright!", "okay": "Alright!",
               "tired": "Rest is important — take it easy. Want a short, easy lesson?",
               "sad": "I'm sorry to hear that. Learning a little English can lift your mood — "
                      "let's keep it gentle today.",
               "bad": "I'm sorry. Let's take it one small step at a time together."}
        return {"reply": f"{ups.get(feeling, 'Thanks for sharing!')} What did you do today? "
                         "Try a full sentence: \"Today I ...\"",
                "corrections": corrections, "hint_hi": "आज मैंने ... किया" if mode == "beginner" else None,
                "source": "tutor", "note": FALLBACK_NOTE}

    # --- Questions ---------------------------------------------------------
    if text.endswith("?"):
        if re.search(r"where are you from", low):
            reply = ("I teach in the LINGORA AI classroom! But more importantly — where are you from? "
                     "Say: \"I am from ...\"")
        elif re.search(r"why", low):
            reply = ("Great question! In English we often answer with \"Because ...\". "
                     "Try answering your own question with a because-sentence.")
        else:
            reply = ("Good question! Here's how I'd answer simply, then you try: "
                     "first give a short answer, then add one detail. What's your answer?")
        return {"reply": reply, "corrections": corrections, "hint_hi": hint_hi,
                "source": "tutor", "note": FALLBACK_NOTE}

    # --- Statements: acknowledge + level-appropriate follow-up -------------
    pool = (FOLLOW_UPS_BEGINNER if mode == "beginner"
            else FOLLOW_UPS_ADVANCED if mode == "advanced"
            else FOLLOW_UPS_INTERMEDIATE)
    ack = "Good sentence!" if not corrections else "Thanks for trying — small fix noted above."
    reply = f"{ack} "
    if corrections:
        c = corrections[0]
        reply += f'Try this: "{c["right"]}" — {c["why"]} '
    reply += pool[len(history or []) % len(pool)]
    if mode == "beginner" and not hint_hi:
        # sprinkle a helpful Hindi gloss for a word the learner used
        for word, gloss in HINDI_GLOSS.items():
            if word.split()[0] in low:
                hint_hi = f"{word} = {gloss}"
                break
    return {"reply": reply.strip(), "corrections": corrections, "hint_hi": hint_hi,
            "source": "tutor", "note": FALLBACK_NOTE}


# --- Optional LLM adapter ---------------------------------------------------
SYSTEM_TEMPLATE = (
    "You are Panda, a warm, patient English teacher for learners in {learner_name}'s level "
    "({mode}). Teach spoken English from beginner to advanced. Rules: never shame or mock; "
    "keep replies short (under 80 words for beginner, 120 for intermediate, 160 for advanced); "
    "correct mistakes gently with a one-line explanation and a natural alternative; ask one "
    "follow-up question to keep the learner speaking; for beginners you may add a short Hindi "
    "hint in parentheses; you are an educational guide, never an official certification, and "
    "you never claim perfect pronunciation assessment. If roleplay scenario '{scenario}' is "
    "active, stay in that role (e.g. waiter, interviewer) and keep the learner practicing real "
    "phrases. Speak simple, practical English."
)


async def llm_reply(user_text: str, mode: str, learner_name: str,
                    history: list[dict], scenario: str) -> dict | None:
    """Call a configured OpenAI-compatible provider. Returns None on any failure."""
    if not settings.LLM_API_KEY:
        return None
    import httpx

    messages = [{"role": "system", "content": SYSTEM_TEMPLATE.format(
        learner_name=learner_name or "the learner", mode=mode, scenario=scenario or "none")}]
    for h in history[-12:]:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": user_text})
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(
                f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"},
                json={"model": settings.LLM_MODEL, "messages": messages, "max_tokens": 400},
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()
            return {"reply": content, "corrections": [], "hint_hi": None,
                    "source": "ai", "note": None}
    except Exception:
        return None  # caller falls back honestly
