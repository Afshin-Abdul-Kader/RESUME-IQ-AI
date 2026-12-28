import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
client = genai.Client(api_key=API_KEY) if API_KEY else None

def gemini_ready():
    return client is not None

async def ask_gemini(system_instruction: str, prompt: str) -> str:
    if not client:
        return ("Gemini is not configured yet. Add GEMINI_API_KEY to your .env file, "
                "restart the server, and try again.")
    try:
        response = await client.aio.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.35,
                max_output_tokens=2200
            )
        )
        return response.text or "I couldn't generate a response. Please try again."
    except Exception as exc:
        return f"Gemini request failed. Check your API key, model access and quota. Details: {str(exc)[:300]}"

async def ask_json(system_instruction: str, prompt: str, fallback):
    raw = await ask_gemini(
        system_instruction + "\nReturn only valid JSON. Do not use markdown fences.",
        prompt
    )
    import json, re
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}|\[.*\]", raw, re.S)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                pass
    return fallback
