
import json
import os

from google import genai
from dotenv import load_dotenv

load_dotenv()


ALLOWED_OPERATIONS = {
    "fetch_failed_transactions": {
        "description": "Fetch failed payment transactions",
        "approval": False,
    },
    "analyze_failure_reasons": {
        "description": "Identify common payment failure reasons",
        "approval": False,
    },
    "compare_transactions": {
        "description": "Compare current and previous day transactions",
        "approval": False,
    },
    "generate_report": {
        "description": "Generate a payment investigation report",
        "approval": False,
    },
}


def deterministic_plan(objective: str) -> list:
    """Fallback planner that works without an AI API."""

    text = objective.lower()
    tools = []

    payment_related = any(
        word in text
        for word in ["payment", "transaction", "failed", "failure"]
    )

    if payment_related:
        tools.extend([
            "fetch_failed_transactions",
            "analyze_failure_reasons",
        ])

    if any(word in text for word in ["compare", "yesterday", "previous day"]):
        if "compare_transactions" not in tools:
            tools.append("compare_transactions")

    if any(word in text for word in ["report", "prepare", "summarize"]):
        if "generate_report" not in tools:
            tools.append("generate_report")

    return tools


def ai_plan(objective: str) -> list:
    """Use Gemini to interpret the objective and select registered tools."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("Gemini API key not configured")

    client = genai.Client(api_key=api_key)

    available_tools = list(ALLOWED_OPERATIONS.keys())

    prompt = f"""
You are the intent interpretation engine of WebIntentOS.

Convert the user's business objective into an ordered list of
registered operations.

Available operations:
{json.dumps(available_tools)}

Rules:
1. Select only operations from the available list.
2. Never invent tools.
3. Preserve the user's requested objective.
4. Fetch relevant data before analyzing it.
5. Generate a report only when requested.
6. Do not execute anything.
7. Return JSON only.

Required JSON format:
{{
    "tools": [
        "fetch_failed_transactions",
        "analyze_failure_reasons"
    ]
}}

User objective:
{objective}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        },
    )

    data = json.loads(response.text)

    if not isinstance(data.get("tools"), list):
        raise ValueError("Invalid AI planning response")

    return data["tools"]


def create_plan(objective: str) -> dict:
    if not objective or len(objective.strip()) < 5:
        return {
            "status": "needs_clarification",
            "message": "Please provide a more specific objective.",
            "steps": [],
        }

    try:
        tools = ai_plan(objective)
        planner_type = "gemini"

    except Exception:
        # Keep the application functional if AI is unavailable.
        tools = deterministic_plan(objective)
        planner_type = "deterministic_fallback"

    if not tools:
        return {
            "status": "needs_clarification",
            "message": "Could not identify a supported business operation.",
            "steps": [],
        }

    # Independently validate AI output.
    if any(tool not in ALLOWED_OPERATIONS for tool in tools):
        return {
            "status": "needs_clarification",
            "message": "The planner generated an unsupported operation.",
            "steps": [],
        }

    # Remove duplicate operations while preserving their order.
    tools = list(dict.fromkeys(tools))

    steps = []

    for index, tool in enumerate(tools, start=1):
        operation = ALLOWED_OPERATIONS[tool]

        steps.append({
            "step": index,
            "tool": tool,
            "description": operation["description"],
            "requires_approval": operation["approval"],
        })

    return {
        "status": "planned",
        "objective": objective,
        "planner": planner_type,
        "steps": steps,
        "total_steps": len(steps),
    }
