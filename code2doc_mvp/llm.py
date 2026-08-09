from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class LLMClient(Protocol):
    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        """Return a chat completion response."""


@dataclass
class OpenAICompatibleConfig:
    api_key: str
    base_url: str
    model: str
    provider: str
    timeout: int = 60

    @property
    def normalized_base_url(self) -> str:
        return self.base_url.rstrip("/")


class OpenAICompatibleClient:
    """Minimal OpenAI-compatible chat client using only Python stdlib."""

    def __init__(self, config: OpenAICompatibleConfig):
        self.config = config

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        url = f"{self.config.normalized_base_url}/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(f"{self.config.provider} API request failed: {exc}") from exc
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"{self.config.provider} API returned an unexpected response shape") from exc


def parse_env_file(path: str | Path) -> dict[str, str]:
    env_path = Path(path)
    if not env_path.exists() or not env_path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


def load_env_values(repo_root: str | Path | None = None, env_file: str | Path | None = None) -> dict[str, str]:
    values: dict[str, str] = {}
    cwd_env = Path.cwd() / ".env"
    if cwd_env.exists():
        values.update(parse_env_file(cwd_env))
    if repo_root is not None:
        repo_env = Path(repo_root).resolve() / ".env"
        if repo_env.exists():
            values.update(parse_env_file(repo_env))
    if env_file is not None:
        values.update(parse_env_file(env_file))
    for key in [
        "DEEPSEEK_API_KEY",
        "DEEPSEEK_BASE_URL",
        "DEEPSEEK_MODEL",
        "QWEN_API_KEY",
        "DASHSCOPE_API_KEY",
        "QWEN_BASE_URL",
        "QWEN_MODEL",
        "OPENAI_BASE_URL",
        "LLM_PROVIDER",
    ]:
        if os.getenv(key):
            values[key] = os.getenv(key, "")
    return values


def _value(values: dict[str, str], key: str, explicit: str | None = None, default: str = "") -> str:
    if explicit:
        return explicit
    return values.get(key) or default


@dataclass
class QwenConfig(OpenAICompatibleConfig):
    model: str = "qwen3-32b"
    provider: str = "qwen"

    @classmethod
    def from_env(
        cls,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        repo_root: str | Path | None = None,
        env_file: str | Path | None = None,
    ) -> "QwenConfig | None":
        values = load_env_values(repo_root=repo_root, env_file=env_file)
        resolved_api_key = api_key or values.get("QWEN_API_KEY") or values.get("DASHSCOPE_API_KEY")
        resolved_base_url = base_url or values.get("QWEN_BASE_URL") or values.get("OPENAI_BASE_URL")
        resolved_model = model or values.get("QWEN_MODEL") or "qwen3-32b"
        if not resolved_api_key or not resolved_base_url:
            return None
        return cls(api_key=resolved_api_key, base_url=resolved_base_url, model=resolved_model, provider="qwen")


class QwenClient(OpenAICompatibleClient):
    def __init__(self, config: QwenConfig):
        super().__init__(config)


@dataclass
class DeepSeekConfig(OpenAICompatibleConfig):
    model: str = "deepseek-chat"
    provider: str = "deepseek"

    @classmethod
    def from_env(
        cls,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        repo_root: str | Path | None = None,
        env_file: str | Path | None = None,
    ) -> "DeepSeekConfig | None":
        values = load_env_values(repo_root=repo_root, env_file=env_file)
        resolved_api_key = api_key or values.get("DEEPSEEK_API_KEY")
        resolved_base_url = base_url or values.get("DEEPSEEK_BASE_URL") or "https://api.deepseek.com/v1"
        resolved_model = model or values.get("DEEPSEEK_MODEL") or "deepseek-chat"
        if not resolved_api_key:
            return None
        return cls(
            api_key=resolved_api_key,
            base_url=resolved_base_url,
            model=resolved_model,
            provider="deepseek",
        )


class DeepSeekClient(OpenAICompatibleClient):
    def __init__(self, config: DeepSeekConfig):
        super().__init__(config)


def optional_qwen_client(repo_root: str | Path | None = None, env_file: str | Path | None = None) -> QwenClient | None:
    config = QwenConfig.from_env(repo_root=repo_root, env_file=env_file)
    if config is None:
        return None
    return QwenClient(config)


def optional_deepseek_client(
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    repo_root: str | Path | None = None,
    env_file: str | Path | None = None,
) -> DeepSeekClient | None:
    config = DeepSeekConfig.from_env(
        api_key=api_key,
        base_url=base_url,
        model=model,
        repo_root=repo_root,
        env_file=env_file,
    )
    if config is None:
        return None
    return DeepSeekClient(config)


def resolve_provider(provider: str | None = None, repo_root: str | Path | None = None, env_file: str | Path | None = None) -> str:
    values = load_env_values(repo_root=repo_root, env_file=env_file)
    return (provider or values.get("LLM_PROVIDER") or "deepseek").lower().strip()


def build_llm_client(
    provider: str = "deepseek",
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    repo_root: str | Path | None = None,
    env_file: str | Path | None = None,
) -> LLMClient | None:
    normalized = resolve_provider(provider, repo_root=repo_root, env_file=env_file)
    if normalized in {"", "none", "off", "disabled"}:
        return None
    if normalized == "deepseek":
        return optional_deepseek_client(api_key=api_key, base_url=base_url, model=model, repo_root=repo_root, env_file=env_file)
    if normalized == "qwen":
        return optional_qwen_client(repo_root=repo_root, env_file=env_file) if not any([api_key, base_url, model]) else (
            QwenClient(QwenConfig.from_env(api_key=api_key, base_url=base_url, model=model, repo_root=repo_root, env_file=env_file))
            if QwenConfig.from_env(api_key=api_key, base_url=base_url, model=model, repo_root=repo_root, env_file=env_file)
            else None
        )
    raise ValueError(f"Unsupported LLM provider: {provider}")
