import os
import json
from openai import AsyncOpenAI
from prompts import SYSTEM_PROMPT, GENERATE_INVITE_PROMPT

client = AsyncOpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

MODEL = "qwen3-max-2026-01-23"

# Session store: { open_id: { messages, recommendations, prefs } }
sessions: dict[str, dict] = {}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "show_recommendation_card",
            "description": (
                "Display a recommendation card with 3 weekend activity options. "
                "Call this once you have collected city, activity type, group size, and budget, "
                "and have generated the 3 recommendations yourself."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "recommendations": {
                        "type": "array",
                        "minItems": 3,
                        "maxItems": 3,
                        "items": {
                            "type": "object",
                            "properties": {
                                "title":      {"type": "string", "description": "Short activity name"},
                                "description":{"type": "string", "description": "1-2 sentences on what to do and why it fits"},
                                "buddy_type": {"type": "string", "description": "Ideal companion type"},
                                "cost":       {"type": "string", "description": "Estimated cost per person"},
                            },
                            "required": ["title", "description", "buddy_type", "cost"],
                        },
                    }
                },
                "required": ["recommendations"],
            },
        },
    }
]


def get_session(open_id: str) -> dict:
    if open_id not in sessions:
        sessions[open_id] = {"messages": [], "recommendations": [], "prefs": {}}
    return sessions[open_id]


def reset_session(open_id: str):
    sessions[open_id] = {"messages": [], "recommendations": [], "prefs": {}}


async def generate_invite(activity: dict, prefs: dict) -> str:
    prompt = GENERATE_INVITE_PROMPT.format(
        title=activity["title"],
        description=activity["description"],
        group_size=prefs.get("group_size", ""),
        city=prefs.get("city", ""),
        cost=activity["cost"],
    )
    resp = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
    )
    return resp.choices[0].message.content.strip()


async def run_agent(open_id: str, user_text: str) -> tuple[str, object]:
    """
    Returns ("text", str) for a plain reply, or ("card", list[dict]) when
    the LLM calls show_recommendation_card.
    """
    session = get_session(open_id)
    session["messages"].append({"role": "user", "content": user_text})

    response = await client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + session["messages"],
        tools=TOOLS,
        tool_choice="auto",
    )

    msg = response.choices[0].message
    print(f"[run_agent] finish_reason={response.choices[0].finish_reason} tool_calls={bool(msg.tool_calls)} content={repr(msg.content)[:80]}")

    if msg.tool_calls:
        tool_call = msg.tool_calls[0]
        args = json.loads(tool_call.function.arguments)
        recs = args["recommendations"]
        session["recommendations"] = recs

        session["messages"].append(msg)
        session["messages"].append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": "Card displayed.",
        })

        return ("card", recs)

    session["messages"].append({"role": "assistant", "content": msg.content})
    return ("text", msg.content)
