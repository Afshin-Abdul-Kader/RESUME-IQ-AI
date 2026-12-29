
import json
import re

from backend.services.gemini_service import ask_gemini


QUESTION_COUNTS = {
    "mcq": 18,
    "scenario": 6,
    "coding": 6,
}


def parse_json_response(response):
    if isinstance(response, dict):
        return response

    text = str(response).strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise ValueError(f"Gemini returned invalid JSON. Response: {text[:1500]}")


async def generate_mock_test(resume_text, difficulty):
    difficulty = difficulty.lower()

    if difficulty not in {"easy", "medium", "hard"}:
        raise ValueError("Invalid difficulty.")

    prompt = f"""
Generate exactly 30 personalized technical questions based on
the candidate's resume below.

RESUME:
{resume_text[:14000]}

DIFFICULTY: {difficulty}

Question distribution:
18 MCQ, 6 scenario-based, 6 coding.

Return ONLY valid JSON in this format:

{{
  "questions": [
    {{
      "id": 1,
      "type": "mcq",
      "question": "Question text",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "A",
      "explanation": "Explanation"
    }},
    {{
      "id": 19,
      "type": "scenario",
      "question": "Scenario question",
      "evaluation_criteria": "Expected answer points"
    }},
    {{
      "id": 25,
      "type": "coding",
      "question": "Coding problem",
      "evaluation_criteria": "Expected solution"
    }}
  ]
}}

Use IDs 1 to 30. Do not provide answers for scenario
or coding questions. MCQ answers must match one option.
"""

    response = await ask_gemini(
        "You are an expert technical assessment designer. Return JSON only.",
        prompt
    )

    data = parse_json_response(response)
    questions = data.get("questions", [])

    if len(questions) != 30:
        raise ValueError(
            f"Expected 30 questions, got {len(questions)}."
        )

    counts = {"mcq": 0, "scenario": 0, "coding": 0}

    for index, question in enumerate(questions, start=1):
        question["id"] = index
        kind = question.get("type", "").lower()

        if kind not in counts:
            raise ValueError("Invalid question type.")

        counts[kind] += 1

        if not question.get("question"):
            raise ValueError("Missing question text.")

        if kind == "mcq":
            options = question.get("options", [])
            if len(options) != 4:
                raise ValueError("MCQ must have four options.")
            if question.get("correct_answer") not in options:
                raise ValueError("Invalid MCQ correct answer.")

    if counts != QUESTION_COUNTS:
        raise ValueError(f"Incorrect question distribution: {counts}")

    return questions


async def evaluate_written_answers(questions, answers):
    items = []

    for question in questions:
        if question["type"] in ("scenario", "coding"):
            items.append({
                "id": question["id"],
                "type": question["type"],
                "question": question["question"],
                "criteria": question.get("evaluation_criteria", ""),
                "candidate_answer": str(
                    answers.get(str(question["id"]), "")
                )
            })

    if not items:
        return {}

    prompt = f"""
Evaluate these candidate answers fairly:

{json.dumps(items, ensure_ascii=False)}

Give each answer a score from 0 to 1 and useful feedback.
For coding, assess correctness, logic and edge cases.

Return ONLY JSON:
{{
  "evaluations": [
    {{
      "id": 19,
      "score": 0.8,
      "feedback": "Good answer, but explain error handling."
    }}
  ]
}}
"""

    response = await ask_gemini(
    "You are an expert technical assessment designer. Return valid JSON only.",
    prompt,
    response_mime_type="application/json"
)

    data = parse_json_response(response)
    results = {}

    for item in data.get("evaluations", []):
        question_id = int(item["id"])
        score = max(0.0, min(1.0, float(item["score"])))

        results[question_id] = {
            "score": score,
            "feedback": str(item.get("feedback", "Evaluated."))
        }

    for item in items:
        question_id = item["id"]
        if question_id not in results:
            results[question_id] = {
                "score": 0.0,
                "feedback": "Could not evaluate this answer."
            }

    return results
