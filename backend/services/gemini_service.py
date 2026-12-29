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

async def ask_gemini(system_instruction, prompt, response_mime_type=None):
    if not client:
        raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")

    config_options = {
        "system_instruction": system_instruction,
        "temperature": 0.2,
    }

    if response_mime_type:
        config_options["response_mime_type"] = response_mime_type

    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(**config_options),
    )

    return response.text or ""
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
