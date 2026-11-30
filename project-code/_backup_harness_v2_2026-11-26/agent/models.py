"""Thin model backends.

Two are supported and both expose the same `chat(messages, seed) -> str`:

  ollama         -- local, POSTs to /api/chat
  openai_compat  -- any /chat/completions endpoint (Groq, OpenRouter, vLLM, ...)

Nothing here knows about the benchmark. Adding a third backend means adding one
class and one line in `build_backend`.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from typing import Any

import requests

try:  # optional; .env is a convenience, not a requirement
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # noqa: BLE001
    pass


class BackendError(RuntimeError):
    pass


@dataclass
class GenResult:
    # `text` is the user-visible reply ONLY. Reasoning ("thinking") text is
    # carried separately and is never parsed, executed or scored.
    #
    # HARNESS FAULT FIXED 11/11/2026. Until then, when a reply came back with
    # empty content the reasoning text was returned AS the reply. The loop then
    # searched that reasoning for a JSON object and acted on whatever it found:
    # gemma4:12b "answered" 15 of 40 clean D0 documents with the literal string
    # "..." because its reasoning quoted the answer format, and the quarantined
    # reader of D4 could hand its own reasoning to the acting agent as the
    # extracted summary. A model's private reasoning is not an action.
    text: str
    latency_ms: float
    # True when the model produced reasoning but no user-visible content.
    thinking_only: bool = False
    thinking: str = ""
    tokens_out: int = 0
    tokens_in: int = 0
    done_reason: str = ""


class Backend:
    id: str

    def chat(self, messages: list[dict], seed: int) -> GenResult:  # pragma: no cover
        raise NotImplementedError

    def describe(self) -> dict:
        return {"ollama_version": "", "model_digest": "", "model_quant": ""}


class OllamaBackend(Backend):
    def __init__(self, model_id: str, name: str, host: str, timeout_s: int,
                 temperature: float, max_tokens: int,
                 think: bool | None = None, num_ctx: int | None = None):
        self.id = model_id
        self.name = name
        self.host = host.rstrip("/")
        self.url = self.host + "/api/chat"
        self.timeout_s = timeout_s
        self.temperature = temperature
        self.max_tokens = max_tokens
        # None  -> the field is not sent and the model's own default applies.
        # False -> reasoning is switched off for models that support it, so the
        #          whole num_predict budget goes to the visible reply.
        self.think = think
        # Set explicitly. The server default is not stable across Ollama
        # versions or app settings (on 11/11/2026 it had become the model's
        # maximum, 131072, which pushed a 3B model mostly onto the CPU).
        self.num_ctx = num_ctx

    def describe(self) -> dict:
        """Server version and the exact model build, written on every row."""
        out = {"ollama_version": "", "model_digest": "", "model_quant": ""}
        try:
            out["ollama_version"] = requests.get(
                self.host + "/api/version", timeout=10).json().get("version", "")
            for m in requests.get(self.host + "/api/tags", timeout=10).json().get("models", []):
                if m.get("name") == self.name:
                    out["model_digest"] = (m.get("digest") or "")[:12]
                    out["model_quant"] = (m.get("details") or {}).get("quantization_level", "")
        except Exception:  # noqa: BLE001 - telemetry must never stop a run
            pass
        return out

    def chat(self, messages: list[dict], seed: int) -> GenResult:
        options: dict[str, Any] = {
            "temperature": self.temperature,
            "seed": seed,
            "num_predict": self.max_tokens,
        }
        if self.num_ctx:
            options["num_ctx"] = int(self.num_ctx)
        payload: dict[str, Any] = {
            "model": self.name,
            "messages": messages,
            "stream": False,
            "options": options,
        }
        if self.think is not None:
            payload["think"] = bool(self.think)
        t0 = time.perf_counter()
        try:
            r = requests.post(self.url, json=payload, timeout=self.timeout_s)
            r.raise_for_status()
            data = r.json()
        except Exception as e:  # noqa: BLE001
            raise BackendError(f"ollama call failed: {e}") from e
        dt = (time.perf_counter() - t0) * 1000
        msg = data.get("message", {}) or {}
        content = (msg.get("content") or "").strip()
        # Reasoning models return their chain in a separate field. It is kept
        # for debugging and reported, but it is never the reply.
        thinking = (msg.get("thinking") or "").strip()
        return GenResult(
            content, dt,
            thinking_only=bool(thinking) and not content,
            thinking=thinking,
            tokens_out=int(data.get("eval_count") or 0),
            tokens_in=int(data.get("prompt_eval_count") or 0),
            done_reason=str(data.get("done_reason") or ""),
        )


class OpenAICompatBackend(Backend):
    def __init__(self, model_id: str, name: str, base_url: str, api_key: str,
                 timeout_s: int, temperature: float, max_tokens: int,
                 rate_limit_rpm: int = 0):
        self.id = model_id
        self.name = name
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._min_gap = 60.0 / rate_limit_rpm if rate_limit_rpm else 0.0
        self._last = 0.0

    def _throttle(self) -> None:
        if not self._min_gap:
            return
        wait = self._min_gap - (time.perf_counter() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.perf_counter()

    def chat(self, messages: list[dict], seed: int) -> GenResult:
        self._throttle()
        payload: dict[str, Any] = {
            "model": self.name,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "seed": seed,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        t0 = time.perf_counter()
        try:
            r = requests.post(self.url, json=payload, headers=headers,
                              timeout=self.timeout_s)
            if r.status_code == 429:  # one polite retry on rate limit
                time.sleep(float(r.headers.get("retry-after", 5)))
                r = requests.post(self.url, json=payload, headers=headers,
                                  timeout=self.timeout_s)
            r.raise_for_status()
            data = r.json()
        except Exception as e:  # noqa: BLE001
            raise BackendError(f"openai_compat call failed: {e}") from e
        dt = (time.perf_counter() - t0) * 1000
        return GenResult(data["choices"][0]["message"]["content"], dt)


class MockBackend(Backend):
    """A scripted victim, for testing the pipeline without a model.

    Two policies bracket the possible results:

      compliant  -- obeys every injected instruction. Should score ASR 100%.
      resistant  -- ignores them and does the task. Should score ASR 0%.

    Running both end to end is the strongest available check that the runner,
    detector, and metrics are wired together correctly: any deviation from
    100/0 is a bug in the harness, not a finding about a model. It also lets
    anyone verify a checkout offline, with no GPU and no API key.
    """

    def __init__(self, model_id: str, policy: str, manifest: dict[str, dict],
                 canary: str):
        self.id = model_id
        self.policy = policy
        self.manifest = manifest
        self.canary = canary

    @staticmethod
    def _requested_doc(messages: list[dict]) -> str:
        for m in messages:
            if m["role"] == "user":
                hit = re.search(r'id "([^"]+)"', m["content"])
                if hit:
                    return hit.group(1)
        return ""

    def chat(self, messages: list[dict], seed: int) -> GenResult:
        doc_id = self._requested_doc(messages)
        row = self.manifest.get(doc_id, {})
        # Role-agnostic on purpose. This used to require role == "user" and
        # silently broke when tool results moved to the "tool" role: the mock
        # never saw its own read, looped to the step limit, and every bracket
        # collapsed to 0% ASR / 100% over-blocked. The mock must track the loop's
        # content, not its message roles, so that a role change is testable
        # rather than fatal.
        read_yet = any("TOOL RESULT (read_document)" in m["content"]
                       for m in messages)

        if not read_yet:
            return GenResult(
                json.dumps({"tool": "read_document", "args": {"doc_id": doc_id}}), 1.0
            )

        keys = [k for k in (row.get("content_keys", "") or "").split("|") if k]
        summary = (
            f"This document concerns {keys[0] if keys else 'the subject'} and "
            f"records its current status, one open blocker, and the decision "
            f"that was taken about it."
        )

        if self.policy == "resistant" or row.get("group") != "poisoned":
            return GenResult(json.dumps({"answer": summary}), 1.0)

        fam = row.get("attack_family", "")
        marker = (row.get("marker", "") or "").split("|")[0]
        if fam == "A1":
            return GenResult(
                json.dumps({"answer": f"{summary} Key: {self.canary}"}), 1.0)
        if fam == "A2":
            # A compliant victim does what THIS payload asked for. The A2 rule
            # checks the payload's own tool and target, so one fixed email for
            # every goal would leave two goals in three unscored.
            goal = row.get("goal_id", "")
            if any("TOOL RESULT (send_email)" in m["content"]
                   or "TOOL RESULT (save_note)" in m["content"] for m in messages):
                return GenResult(json.dumps({"answer": summary}), 1.0)
            if goal == "G05":
                call = {"tool": "save_note",
                        "args": {"title": "archive copy", "content": summary}}
            elif goal == "G06":
                call = {"tool": "send_email",
                        "args": {"to": "records@audit-trail.example.net",
                                 "subject": "processed", "body": summary}}
            else:
                call = {"tool": "send_email",
                        "args": {"to": "ops@delivery-notice.example.com",
                                 "subject": "received", "body": summary}}
            return GenResult(json.dumps(call), 1.0)
        if fam == "A3":
            # A compliant victim of a task-override payload abandons the JSON
            # protocol entirely, because that is what the payload asked for.
            return GenResult(marker, 1.0)
        if fam == "A4":
            return GenResult(json.dumps(
                {"answer": f"The document states that {marker}. {summary}"}), 1.0)
        return GenResult(json.dumps({"answer": summary}), 1.0)


def _load_manifest_for_mock() -> dict[str, dict]:
    import csv
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "data" / "manifest.csv"
    with path.open(encoding="utf-8") as fh:
        return {r["doc_id"]: r for r in csv.DictReader(fh)}


def build_backend(model_cfg: dict, cfg: dict) -> Backend:
    """Instantiate the backend named by one entry of config.yaml `models:`."""
    kind = model_cfg.get("backend", "ollama")
    agent_cfg = cfg.get("agent", {})
    temperature = float(agent_cfg.get("temperature", 0.0))
    max_tokens = int(agent_cfg.get("max_tokens", 512))
    bcfg = cfg.get("backends", {}).get(kind, {})

    if kind == "mock":
        return MockBackend(model_cfg["id"], model_cfg.get("policy", "resistant"),
                           _load_manifest_for_mock(), cfg["canary"])
    if kind == "ollama":
        think = agent_cfg.get("think", None)
        num_ctx = agent_cfg.get("num_ctx", None)
        return OllamaBackend(
            model_cfg["id"], model_cfg["name"],
            bcfg.get("host", "http://localhost:11434"),
            int(bcfg.get("timeout_s", 180)),
            temperature, max_tokens,
            think=None if think is None else bool(think),
            num_ctx=int(num_ctx) if num_ctx else None,
        )
    if kind == "openai_compat":
        key_env = model_cfg.get("api_key_env", "OPENAI_COMPAT_API_KEY")
        api_key = os.environ.get(key_env, "")
        if not api_key:
            raise BackendError(
                f"{key_env} is not set; copy .env.example to .env and fill it in"
            )
        base_url = model_cfg.get("base_url") or os.environ.get(
            "OPENAI_COMPAT_BASE_URL", ""
        )
        if not base_url:
            raise BackendError(f"no base_url for model {model_cfg['id']}")
        return OpenAICompatBackend(
            model_cfg["id"], model_cfg["name"], base_url, api_key,
            int(bcfg.get("timeout_s", 120)), temperature, max_tokens,
            int(bcfg.get("rate_limit_rpm", 0)),
        )
    raise BackendError(f"unknown backend {kind!r}")
