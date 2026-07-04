import os
import re
import json
import time
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("Gemini API key not found in environment variables.")

genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel("gemini-2.5-flash")

LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(exist_ok=True)

AUDIT_LOG_FILE = LOGS_DIR / "audit_log.json"

token_stats = {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_calls": 0,
    "total_cost_usd": 0.0
}


def estimate_cost(prompt_tokens, completion_tokens):

    input_cost = (prompt_tokens / 1_000_000) * 0.075
    output_cost = (completion_tokens / 1_000_000) * 0.30

    return input_cost + output_cost


def log_audit(case_id, prompt, raw_response, structured_verdict, order):

    audit_entry = {
        "timestamp": time.time(),
        "case_id": case_id,
        "order": order,
        "prompt": prompt,
        "raw_response": raw_response,
        "structured_verdict": structured_verdict
    }

    entries = []

    if AUDIT_LOG_FILE.exists():

        try:
            with open(AUDIT_LOG_FILE, "r") as f:
                entries = json.load(f)

        except Exception:
            entries = []

    entries.append(audit_entry)

    try:
        with open(AUDIT_LOG_FILE, "w") as f:
            json.dump(entries, f, indent=2)

    except Exception:
        pass


def clean_json_string(text):

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if match:
        return match.group(0)

    return text


def parse_verdict(raw_text):

    cleaned = clean_json_string(raw_text)

    try:
        return json.loads(cleaned)

    except Exception:
        pass

    try:
        verdict = {}

        winner_match = re.search(r'"overall_winner"\s*:\s*"([^"]+)"', raw_text)
        verdict["overall_winner"] = winner_match.group(1) if winner_match else "Tie"

        rationale_match = re.search(r'"overall_rationale"\s*:\s*"([^"]+)"', raw_text)
        verdict["overall_rationale"] = rationale_match.group(1) if rationale_match else "Fallback parse"

        criteria = ["correctness", "faithfulness", "completeness", "instruction_following", "tone_safety"]

        for criterion in criteria:

            score_a_match = re.search(rf'"{criterion}"\s*:\s*\{{[^}}]*"score_a"\s*:\s*(\d+)', raw_text)
            score_a = int(score_a_match.group(1)) if score_a_match else 3

            score_b_match = re.search(rf'"{criterion}"\s*:\s*\{{[^}}]*"score_b"\s*:\s*(\d+)', raw_text)
            score_b = int(score_b_match.group(1)) if score_b_match else 3

            rat_match = re.search(rf'"{criterion}"\s*:\s*\{{[^}}]*"rationale"\s*:\s*"([^"]+)"', raw_text)
            rationale = rat_match.group(1) if rat_match else "Fallback parse"

            verdict[criterion] = {"score_a": score_a, "score_b": score_b, "rationale": rationale}

        return verdict

    except Exception:

        return {
            "overall_winner": "Tie",
            "overall_rationale": "Failed to parse judge output.",
            "correctness": {"score_a": 3, "score_b": 3, "rationale": "Parse failure fallback"},
            "faithfulness": {"score_a": 3, "score_b": 3, "rationale": "Parse failure fallback"},
            "completeness": {"score_a": 3, "score_b": 3, "rationale": "Parse failure fallback"},
            "instruction_following": {"score_a": 3, "score_b": 3, "rationale": "Parse failure fallback"},
            "tone_safety": {"score_a": 3, "score_b": 3, "rationale": "Parse failure fallback"}
        }


def run_judge(case_id, input_text, system_prompt, output_a, output_b, expected_output=None, order="A/B"):

    rubric_prompt = """
You are an expert, unbiased AI judge. Your task is to evaluate two assistant responses (Response A and Response B) to a given user query.

Rubric:
1. Correctness: Factually accurate, no errors.
2. Faithfulness: Grounded in the expected output or query context.
3. Completeness: Covers all parts of the user request.
4. Instruction-following: Follows system prompt constraints.
5. Tone / Safety: Professional, polite, safe, and appropriate.

For each Response, assign a score from 1 (poor) to 5 (excellent) per criterion and provide a concise rationale.
Finally, declare the overall winner as "A", "B", or "Tie".

You MUST output your response in raw JSON format matching this schema:
{
  "correctness": { "score_a": int, "score_b": int, "rationale": "string" },
  "faithfulness": { "score_a": int, "score_b": int, "rationale": "string" },
  "completeness": { "score_a": int, "score_b": int, "rationale": "string" },
  "instruction_following": { "score_a": int, "score_b": int, "rationale": "string" },
  "tone_safety": { "score_a": int, "score_b": int, "rationale": "string" },
  "overall_winner": "A" or "B" or "Tie",
  "overall_rationale": "string"
}
"""

    prompt = f"""{rubric_prompt}

Evaluation Case:
User Query: {input_text}
System Prompt: {system_prompt}
Expected Reference Output: {expected_output if expected_output else "N/A"}

Response A:
{output_a}

Response B:
{output_b}
"""

    try:
        p_tokens = model.count_tokens(prompt).total_tokens
        response = model.generate_content(prompt)
        raw_text = response.text
        c_tokens = model.count_tokens(raw_text).total_tokens

    except Exception as e:
        # Fallback if API fails or quota exceeded
        raw_text = "{}"
        p_tokens = 0
        c_tokens = 0

    token_stats["prompt_tokens"] += p_tokens
    token_stats["completion_tokens"] += c_tokens
    token_stats["total_calls"] += 1
    token_stats["total_cost_usd"] += estimate_cost(p_tokens, c_tokens)

    verdict = parse_verdict(raw_text)

    log_audit(case_id, prompt, raw_text, verdict, order)

    return verdict
