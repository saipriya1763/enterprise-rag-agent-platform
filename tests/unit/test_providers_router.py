from backend.core.providers import call_gemini_generate, complete_with_fallback


def test_gemini_missing_key_and_offline_fallback() -> None:
    gem = call_gemini_generate("", "gemini-2.5-flash", "sys", "hello", timeout_s=1.0)
    assert gem["ok"] is False
    assert gem["error"] == "MissingApiKey"

    routed = complete_with_fallback(
        groq_api_key="",
        gemini_api_key="",
        groq_model="llama-3.3-70b-versatile",
        gemini_model="gemini-2.5-flash",
        system_prompt="sys",
        user_prompt="hello world",
        timeout_s=1.0,
    )
    assert routed["ok"] is True
    assert routed["provider"] == "offline_fallback"
    assert routed["errors"]["groq"] == "MissingApiKey"
    assert routed["errors"]["gemini"] == "MissingApiKey"
