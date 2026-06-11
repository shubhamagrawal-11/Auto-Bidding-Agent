import requests, time
import sys
sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from config import GROQ_API_KEY, OPENROUTER_API_KEY, YOUR_SKILLS

def _prompt(post_text: str) -> str:
    import re
    clean = re.sub(r'[^\x00-\x7F]+', ' ', post_text).strip()
    return (
        f"You are a freelancer bidding on a project. Write a 2-3 sentence natural, "
        f"human-like comment responding to this post. Keep it under 250 characters. "
        f"Do NOT use bullet points or headers. Sound genuine and conversational, not salesy.\n\n"
        f"Your skills: {YOUR_SKILLS}\n\n"
        f"Post: {clean}\n\n"
        f"Bid comment:"
    )

def _groq(post_text: str) -> str:
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
        json={
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": _prompt(post_text)}],
            "max_tokens": 150,
            "temperature": 0.85,
        },
        timeout=20,
    )
    if resp.status_code == 400:
        print(f"[AI] Groq 400 response: {resp.text[:200]}")
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"].get("content") or ""
    if not content.strip():
        raise Exception("Empty response from Groq")
    return content.strip()

def _openrouter(post_text: str, model: str = "meta-llama/llama-3.3-70b-instruct:free") -> str:
    if not OPENROUTER_API_KEY:
        raise Exception("OPENROUTER_API_KEY is not configured. Set it in browser_session/config.py or use GROQ_API_KEY.")
    resp = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "HTTP-Referer": "https://github.com/auto-bidding-bot",
            "X-Title": "Auto Bidding Bot",
        },
        json={
            "model": model,
            "messages": [{"role": "user", "content": _prompt(post_text)}],
            "max_tokens": 150,
            "temperature": 0.85,
        },
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"].get("content") or ""
    if not content.strip():
        raise Exception(f"Empty response from {model}")
    return content.strip()

FREE_MODELS = [
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "liquid/lfm-2.5-1.2b-instruct:free",
    "qwen/qwen3-coder:free",
]

def generate_comment(post_text: str) -> str:
    if GROQ_API_KEY:
        try:
            print("[AI] Trying Groq...")
            return _groq(post_text)
        except Exception as e:
            print(f"[AI] Groq failed: {e}")
    else:
        print("[AI] No Groq API key configured, skipping Groq.")

    if not OPENROUTER_API_KEY:
        raise Exception("No AI provider is configured: set GROQ_API_KEY or OPENROUTER_API_KEY in browser_session/config.py.")

    for model in FREE_MODELS:
        try:
            print(f"[AI] Trying {model}...")
            return _openrouter(post_text, model)
        except Exception as e:
            print(f"[AI] {model} failed: {e}")

    raise Exception("All AI models failed")
