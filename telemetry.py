import os
from typing import Any, Dict, List, Optional, Tuple

import httpx


def normalize_ingest_url(api_url: str) -> str:
    if not api_url:
        return "http://localhost:8000/api/v1/telemetry/ingest"
    url = api_url.rstrip("/")
    if url.endswith("/telemetry/ingest"):
        return url
    return f"{url}/api/v1/telemetry/ingest"


def normalize_backend_url(api_url: str) -> str:
    if not api_url:
        return "http://localhost:8000"
    url = api_url.rstrip("/")
    if url.endswith("/telemetry/ingest"):
        return url.rsplit("/telemetry/ingest", 1)[0]
    if url.endswith("/api/v1/telemetry/ingest"):
        return url.rsplit("/api/v1/telemetry/ingest", 1)[0]
    return url


class TelemetryEmitter:
    def __init__(self, api_key: str, api_url: Optional[str] = None):
        self.api_key = api_key or os.environ.get("PRECOGX_API_KEY", "")
        self.api_url = api_url or os.environ.get("PRECOGX_API_URL", "")
        self.ingest_url = normalize_ingest_url(self.api_url)
        self.backend_url = normalize_backend_url(self.api_url)
        self._sdk_available = False
        self._client = httpx.Client(timeout=10.0)
        self._sdk = None
        self._sdk_models = None

        try:
            from precogx_sdk.emitter import PrecogXEmitter
            from precogx_sdk.schemas import InteractionEvent, ToolCall

            self._sdk = PrecogXEmitter(backend_url=self.backend_url, api_key=self.api_key)
            self._sdk_models = (InteractionEvent, ToolCall)
            self._sdk_available = True
        except Exception:
            self._sdk_available = False

    @property
    def sdk_available(self) -> bool:
        return self._sdk_available

    def send_interaction(
        self,
        agent_id: str,
        prompt: str,
        response: str,
        tool_calls: List[Dict[str, Any]],
        metadata: Dict[str, Any],
    ) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Missing PRECOGX_API_KEY"

        if self._sdk_available and self._sdk and self._sdk_models:
            InteractionEvent, ToolCall = self._sdk_models
            sdk_tool_calls = [
                ToolCall(
                    tool_name=call.get("tool_name", "unknown_tool"),
                    parameters=call.get("parameters", {}),
                    result=call.get("result"),
                )
                for call in tool_calls
            ]
            interaction = InteractionEvent(
                agent_id=agent_id,
                prompt=prompt,
                response=response,
                tool_calls=sdk_tool_calls,
                metadata=metadata,
            )
            self._sdk.send_interaction(interaction)
            return True, "sdk"

        payload = {
            "agent_id": agent_id,
            "prompt": prompt,
            "response": response,
            "tool_calls": tool_calls,
            "metadata": metadata,
        }
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"}
        try:
            resp = self._client.post(self.ingest_url, json=payload, headers=headers)
            resp.raise_for_status()
            return True, f"http {resp.status_code}"
        except Exception as exc:
            return False, str(exc)
