"""Text-in, text-out model calls for model-backed agents: a local Ollama model or a Claude model.

A model is named by one string, as the environment variables that switch model agents on give it:
`ollama:<model>` runs a model on the local Ollama server (`OLLAMA_HOST`, default
http://127.0.0.1:11434) over the standard library; any other name is a Claude model, called through
the Anthropic SDK, which is imported only then. No key is read or written here.
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Callable

OLLAMA_PREFIX = "ollama:"
OLLAMA_TIMEOUT_S = 600
OLLAMA_CONTEXT = 16384
OLLAMA_MAX_REPLY = 3000


def complete_for(model: str) -> Callable[[str], str]:
    """A function that sends a prompt to the named model and returns its reply text."""
    if model.startswith(OLLAMA_PREFIX):
        return ollama_complete(model[len(OLLAMA_PREFIX) :])
    return anthropic_complete(model)


def ollama_complete(model: str, host: str | None = None) -> Callable[[str], str]:
    host = (host or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
    if not host.startswith("http"):
        host = f"http://{host}"

    def complete(prompt: str) -> str:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"num_ctx": OLLAMA_CONTEXT, "num_predict": OLLAMA_MAX_REPLY},
        }
        request = urllib.request.Request(
            f"{host}/api/chat", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=OLLAMA_TIMEOUT_S) as response:
            return json.loads(response.read())["message"]["content"]

    return complete


def anthropic_complete(model: str) -> Callable[[str], str]:
    import anthropic  # Model code is optional code: the SDK is imported only when a Claude model is used.

    client = anthropic.Anthropic()

    def complete(prompt: str) -> str:
        response = client.beta.messages.create(
            model=model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason == "refusal":
            return ""
        return "".join(block.text for block in response.content if block.type == "text")

    return complete
