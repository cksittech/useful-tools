import json
import re

from data import (
    CODEX_APPROVAL_MODE,
    CODEX_MODEL,
    CODEX_REASONING_EFFORT,
    CODEX_SANDBOX,
    CONFIG_FILE,
    EMPTY_MARKDOWN_MESSAGE,
    EMPTY_REQUEST_MESSAGE,
    LONG_MARKDOWN_MESSAGE,
    LONG_REQUEST_MESSAGE,
    MAX_MARKDOWN_CHARS,
    MAX_REQUEST_CHARS,
    NEW_PROMPT,
    NOT_BLANK_PATTERN,
    REVISE_PROMPT,
    SYSTEM_PROMPT,
    VALIDATION_MESSAGES,
)


class GenerationError(RuntimeError):
    pass


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return {}
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def strip_code_fence(text: str) -> str:
    m = re.fullmatch(r"\s*```[\w-]*\n(.*?)\n?```\s*", text, re.DOTALL)
    return m.group(1) if m else text


def build_prompt(request: str, current: str | None) -> str:
    if not re.search(NOT_BLANK_PATTERN, request):
        raise ValueError(EMPTY_REQUEST_MESSAGE)
    if len(request) > MAX_REQUEST_CHARS:
        raise ValueError(LONG_REQUEST_MESSAGE)
    request = request.strip()
    if current is None:
        return NEW_PROMPT.format(request=request)
    if not re.search(NOT_BLANK_PATTERN, current):
        raise ValueError(EMPTY_MARKDOWN_MESSAGE)
    if len(current) > MAX_MARKDOWN_CHARS:
        raise ValueError(LONG_MARKDOWN_MESSAGE)
    return REVISE_PROMPT.format(request=request, markdown=current)


def validation_message(errors: list) -> str:
    for error in errors:
        loc = error.get("loc") or ("",)
        message = VALIDATION_MESSAGES.get((loc[-1], error.get("type")))
        if message:
            return message
    first = errors[0] if errors else {}
    return f"Bad request: {first.get('msg', 'invalid body')}."


def generate_markdown(request: str, current: str | None = None) -> str:
    prompt = build_prompt(request, current)
    try:
        from openai_codex import ApprovalMode, Codex, Sandbox
    except ImportError:
        raise GenerationError("Codex SDK is missing. Run pip install openai-codex.")
    config = load_config()
    model = config.get("codex_model", CODEX_MODEL)
    effort = config.get("codex_reasoning_effort", CODEX_REASONING_EFFORT)
    try:
        codex = Codex()
    except Exception as e:
        raise GenerationError(f"Cannot start Codex (check that you have run codex login): {e}")
    try:
        thread = codex.thread_start(
            model=model, ephemeral=True, developer_instructions=SYSTEM_PROMPT,
            sandbox=Sandbox(CODEX_SANDBOX), approval_mode=ApprovalMode(CODEX_APPROVAL_MODE),
        )
        result = thread.run(prompt, model=model, effort=effort)
    except Exception as e:
        raise GenerationError(f"Codex generation failed: {e}")
    finally:
        codex.close()
    if result.status.value != "completed" or not result.final_response:
        message = result.error.message if result.error is not None else result.status.value
        raise GenerationError(f"Codex generation failed: {message}")
    return strip_code_fence(result.final_response)
