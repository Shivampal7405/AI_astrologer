"""
app/llm/interpreter.py — Clean LLM interpretation service with validation and retries.
"""

import logging
from typing import Dict, List
from openai import AsyncOpenAI
from app.config import settings

logger = logging.getLogger("kundali.interpreter")

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY, timeout=60.0)

async def generate_from_messages(
    messages: List[Dict[str, str]],
    model: str = "gpt-4o-mini",
    temperature: float = 0.3
) -> str:
    """
    Executes an LLM call using a pre-formatted message list.
    """
    try:
        logger.info("[Interpreter] Calling LLM via Messages (%s)...", model)
        return await _execute_llm_direct(messages, model, temperature)
    except Exception as e:
        logger.error("[Interpreter] Error: %s", e, exc_info=True)
        return _get_fallback_response()

async def generate_from_messages_stream(
    messages: List[Dict[str, str]],
    model: str = "gpt-4o-mini",
    temperature: float = 0.3
):
    """
    Executes a streaming LLM call using a pre-formatted message list.
    """
    try:
        logger.info("[Interpreter] Calling LLM Stream via Messages (%s)...", model)
        async for chunk in _execute_llm_stream_direct(messages, model, temperature):
            yield chunk
    except Exception as e:
        logger.error("[Interpreter] Error during stream: %s", e, exc_info=True)
        # Raise so the SSE adapter emits a structured error event — never yield a raw string.
        raise

async def generate_interpretation(
    prompt: str,
    system_prompt: str,
    model: str = "gpt-4o-mini",
    temperature: float = 0.3,
    lang: str = "en",
) -> str:
    """
    Executes an LLM call to generate a Jyotish interpretation (ASYNCHRONOUS).
    Includes built-in validation and a single retry attempt on failure.
    """
    try:
        logger.info("[Interpreter] Calling LLM Async (%s)...", model)
        response = await _execute_llm(prompt, system_prompt, model, temperature)
        validation = _validate_response(response)
        if validation["status"] == "PASS":
            return response
        logger.warning("[Interpreter] Validation failed: %s. Retrying...", validation['reason'])
        correction_prompt = f"{prompt}\n\n⚠️ CORRECTION: Your previous response was rejected for: {validation['reason']}. Please ensure you follow all system instructions and reasoning markers."
        
        retry_response = await _execute_llm(correction_prompt, system_prompt, model, temperature - 0.1)
        return retry_response

    except Exception as e:
        logger.error("[Interpreter] Error: %s", e, exc_info=True)
        return _get_fallback_response()


def _get_fallback_response() -> str:
    """Return a persona-aligned fallback if interpretation fails."""
    return (
        "Namaste! While I'm currently unable to provide a detailed interpretation through our advanced model, "
        "your chart shows a significant planetary alignment. Based on your birth data, your Moon sign (Rashi) "
        "and active planetary periods (Dasha) provide the primary foundation for your life journey. "
        "Please try asking your specific question again, and I'll do my best to guide you through the stars."
    )

async def _execute_llm_direct(messages: List[Dict[str, str]], model: str, temp: float) -> str:
    """Helper for direct message list calls."""
    completion = await client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temp
    )
    return completion.choices[0].message.content or ""

async def _execute_llm_stream_direct(messages: List[Dict[str, str]], model: str, temp: float):
    """Helper for direct message list streaming calls."""
    stream = await client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temp,
        stream=True
    )
    async for chunk in stream:
        if chunk.choices[0].delta.content is not None:
            yield chunk.choices[0].delta.content

async def _execute_llm(prompt: str, system_prompt: str, model: str, temp: float) -> str:
    """Helper to perform the actual AsyncOpenAI API call."""
    completion = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=temp
    )
    return completion.choices[0].message.content or ""


def _validate_response(text: str) -> Dict[str, str]:
    """
    Performs structural and safety validation on the LLM output.
    Returns: {"status": "PASS"|"FAIL", "reason": "..."}
    """
    if len(text) < 150 or "?" in text:
        return {"status": "PASS", "reason": ""}

    markers = ["Relevant House", "House Lord", "Dasha Influence"]
    found = sum(1 for m in markers if m in text)
    if found < 2:
        return {"status": "FAIL", "reason": f"Missing core reasoning markers (found {found}/3)"}

    BANNED = ["stay positive", "trust the process", "be patient", "opportunity will come"]
    for phrase in BANNED:
        if phrase in text.lower():
            return {"status": "FAIL", "reason": f"Detected banned motivational phrase: '{phrase}'"}
            
    return {"status": "PASS", "reason": ""}

