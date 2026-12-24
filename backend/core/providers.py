import json
from typing import Any
from urllib import error, request


def call_groq_chat(
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_s: float = 20.0,
) -> dict[str, Any]:
    if not api_key:
        return {"ok": False, "provider": "groq", "error": "MissingApiKey"}

    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    req = request.Request(
        url="https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "nexus-ai/0.1",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            content = body["choices"][0]["message"]["content"]
            return {"ok": True, "provider": "groq", "content": content}
    except (error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError) as exc:
        return {"ok": False, "provider": "groq", "error": type(exc).__name__}


def call_gemini_generate(
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_s: float = 20.0,
) -> dict[str, Any]:
    if not api_key:
        return {"ok": False, "provider": "gemini", "error": "MissingApiKey"}

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    req = request.Request(
        url=endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "nexus-ai/0.1",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            parts = body["candidates"][0]["content"]["parts"]
            content = "".join(p.get("text", "") for p in parts)
            return {"ok": True, "provider": "gemini", "content": content}
    except (error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError) as exc:
        return {"ok": False, "provider": "gemini", "error": type(exc).__name__}


def complete_with_fallback(
    groq_api_key: str,
    gemini_api_key: str,
    groq_model: str,
    gemini_model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_s: float = 20.0,
) -> dict[str, Any]:
    groq_res = call_groq_chat(groq_api_key, groq_model, system_prompt, user_prompt, timeout_s=timeout_s)
    if groq_res.get("ok"):
        return groq_res

    gemini_res = call_gemini_generate(gemini_api_key, gemini_model, system_prompt, user_prompt, timeout_s=timeout_s)
    if gemini_res.get("ok"):
        return gemini_res

    return {
        "ok": True,
        "provider": "offline_fallback",
        "content": f"[OFFLINE-FALLBACK] Context received ({len(user_prompt)} chars).",
        "errors": {
            "groq": groq_res.get("error"),
            "gemini": gemini_res.get("error"),
        },
    }
