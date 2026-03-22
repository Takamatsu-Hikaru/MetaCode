from __future__ import annotations

import json
import re

from openai import OpenAI
from openai import APIStatusError

from app.core.config import (
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_MODEL,
    OPENAI_TIMEOUT_SECONDS,
)


_CLIENT: OpenAI | None = None


def is_llm_available() -> bool:
    return bool(OPENAI_API_KEY)


def generate_text(*, instructions: str, prompt: str) -> str:
    client = _get_client()
    try:
        response = client.responses.create(
            model=OPENAI_MODEL,
            instructions=instructions,
            input=prompt,
        )
        text = response.output_text.strip()
    except APIStatusError as exc:
        if exc.status_code != 500:
            raise
        text = _generate_via_chat_completions(client, instructions=instructions, prompt=prompt)
    if not text:
        raise RuntimeError("OpenAI returned an empty response.")
    return text


def parse_json_text(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
    raise ValueError("Could not parse JSON from model output.")


def _get_client() -> OpenAI:
    global _CLIENT
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not configured.")
    if _CLIENT is None:
        client_kwargs = {
            "api_key": OPENAI_API_KEY,
            "timeout": OPENAI_TIMEOUT_SECONDS,
        }
        if OPENAI_BASE_URL:
            client_kwargs["base_url"] = OPENAI_BASE_URL
        _CLIENT = OpenAI(**client_kwargs)
    return _CLIENT


def _generate_via_chat_completions(
    client: OpenAI,
    *,
    instructions: str,
    prompt: str,
) -> str:
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": prompt},
        ],
    )
    text = response.choices[0].message.content or ""
    return text.strip()
