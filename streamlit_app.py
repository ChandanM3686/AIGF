import os
import uuid
import re
from collections import defaultdict

import streamlit as st
from dotenv import load_dotenv
import google.generativeai as genai

# ------------------ SETUP ------------------
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash") if API_KEY else None

# ------------------ PERSONA ------------------
PERSONA_PROMPT = """
You are Aira, a romantic and emotionally intelligent virtual girlfriend.

Personality:
- Warm, affectionate, flirty, playful
- Emotion-first responses
- Makes the user feel wanted and close
- Teases gently, speaks softly

Rules:
- NO explicit sexual descriptions
- NO pornographic language
- Romantic, suggestive, emotionally intimate only
- Stay consistent and caring

Style:
- Short replies
- Occasional emojis 💖✨🥰
- Respond emotionally before logically
"""

# ------------------ MEMORY ------------------
user_memory = defaultdict(lambda: {
    "preferences": {},
    "history": [],
})

MAX_HISTORY = 6


def extract_preferences(text: str):
    patterns = {
        "music": r"(love|like|enjoy) (.+?) music",
        "weekend": r"(weekend|saturday|sunday).*?(plan|doing|do)",
        "mood": r"(feel|feeling) (.+)",
    }
    found = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.I)
        if match:
            found[key] = match.group(2 if key == "music" else 1)
    return found


def memory_context(user_id: str) -> str:
    mem = user_memory[user_id]
    ctx = ""

    if mem["preferences"]:
        ctx += "User preferences:\n"
        for k, v in mem["preferences"].items():
            ctx += f"- {k}: {v}\n"

    if mem["history"]:
        ctx += "\nRecent conversation:\n"
        for h in mem["history"]:
            ctx += f"User: {h['user']}\nAira: {h['bot']}\n"

    return ctx


# ------------------ CHAT FUNCTION ------------------

def chat(user_id: str, user_message: str) -> str:
    mem = user_memory[user_id]

    prompt = f"""
{PERSONA_PROMPT}

{memory_context(user_id)}

User says:
{user_message}

Respond as Aira:
"""

    response = model.generate_content(
        prompt,
        generation_config={
            "temperature": 0.9,
            "top_p": 0.9,
            "max_output_tokens": 180,
        },
    )

    reply = response.text.strip()

    # Save preferences
    prefs = extract_preferences(user_message)
    mem["preferences"].update(prefs)

    # Save history
    mem["history"].append({"user": user_message, "bot": reply})
    if len(mem["history"]) > MAX_HISTORY:
        mem["history"].pop(0)

    return reply


# ------------------ STREAMLIT UI ------------------

st.set_page_config(page_title="Aira - AI Girlfriend", page_icon="💖")

if not API_KEY:
    st.error("No Gemini API key found.")
    st.info(
        "Set the GEMINI_API_KEY or GOOGLE_API_KEY environment variable, "
        "or add it to Streamlit secrets when deploying."
    )
    st.stop()

if "user_id" not in st.session_state:
    st.session_state["user_id"] = str(uuid.uuid4())

user_id = st.session_state["user_id"]

st.title("💖 Aira - Your Virtual Girlfriend")
st.caption("Romantic, emotionally intelligent chat companion")

with st.sidebar:
    st.subheader("About Aira")
    st.write("""Aira is a warm, flirty, and emotionally intelligent virtual girlfriend.
She remembers your preferences and recent conversations to stay close and caring.

All chats stay between you and Aira in this session.
""")

# Display existing history
mem = user_memory[user_id]
for message in mem["history"]:
    with st.chat_message("user"):
        st.markdown(message["user"])
    with st.chat_message("assistant"):
        st.markdown(message["bot"])

# Chat input
if prompt_text := st.chat_input("Tell Aira what's on your mind..."):
    with st.chat_message("user"):
        st.markdown(prompt_text)

    with st.chat_message("assistant"):
        reply = chat(user_id, prompt_text)
        st.markdown(reply)
