"""The agent: the LLM decides which tool to call, we run it, then answer."""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

import db
import tools

load_dotenv("/opt/agentapp/.env")

client = OpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.environ["LLM_BASE_URL"],
    timeout=40.0,
    max_retries=0,
)
MODEL = os.environ["LLM_MODEL"]

SYSTEM_PROMPT = (
    "You are an assistant for a university student who tracks assignments. "
    "You can use tools to save a task, list tasks, mark a task as done and "
    "check today's date. Always call the right tool instead of guessing. "
    "If the user gives a relative date such as 'tomorrow' or 'Friday', first "
    "call get_current_date and convert it to YYYY-MM-DD. After using tools, "
    "answer in one or two short sentences. The user may write in English, "
    "Urdu or Roman Urdu; reply in the same language."
)

MAX_ROUNDS = 6


def _log(user_text, tool_name, args, result):
    try:
        db.log_run(
            user_text[:500],
            tool_name,
            json.dumps(args, ensure_ascii=False)[:1000] if args is not None else None,
            json.dumps(result, ensure_ascii=False, default=str)[:1000]
            if not isinstance(result, str) else result[:1000],
        )
    except Exception:
        pass  # logging must never break the answer


def run_agent(user_text):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_text},
    ]
    steps = []
    for _ in range(MAX_ROUNDS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools.SCHEMAS,
            tool_choice="auto",
        )
        message = response.choices[0].message
        if not message.tool_calls:
            answer = message.content or ""
            if not steps:
                _log(user_text, None, None, answer)
            return answer, steps
        messages.append(message)
        for call in message.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = tools.run_tool(name, args)
            steps.append({"tool": name, "args": args, "result": result})
            _log(user_text, name, args, result)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                }
            )
    return "Sorry, I could not finish this request.", steps
