import os
import json
import re

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

client = genai.Client(api_key=API_KEY) if API_KEY else None


def gemini_ready() -> bool:
    return client is not None


async def ask_gemini(system_instruction: str, prompt: str) -> str:

    if not client:
        raise RuntimeError(
            "Gemini is not configured. Add GEMINI_API_KEY to your .env file."
        )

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

        if not response.text:
            raise RuntimeError("Gemini returned an empty response.")

        return response.text.strip()

    except Exception as exc:
        raise RuntimeError(
            f"Gemini request failed: {str(exc)[:300]}"
        ) from exc


def extract_json(raw: str):
    """Safely extract JSON from a model response."""

    raw = raw.strip()

    # Remove Markdown code fences if present.
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Locate a JSON object or array in the response.
    decoder = json.JSONDecoder()

    for index, character in enumerate(raw):
        if character in "{[":
            try:
                result, _ = decoder.raw_decode(raw[index:])
                return result
            except json.JSONDecodeError:
                continue

    raise ValueError("Gemini returned invalid JSON.")


async def ask_json(system_instruction: str, prompt: str, fallback):

    try:
        raw = await ask_gemini(
            system_instruction
            + "\nReturn only valid JSON. Do not use Markdown fences.",
            prompt
        )

        return extract_json(raw)

    except Exception as exc:
        print(f"[ResumeIQ AI] JSON generation failed: {exc}")
        return fallback