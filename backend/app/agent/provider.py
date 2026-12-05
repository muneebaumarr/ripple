from asyncio import sleep
from dataclasses import dataclass
from json import dumps
from math import ceil, isfinite
from time import monotonic
from typing import Protocol

import httpx


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict


@dataclass(frozen=True, slots=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True, slots=True)
class Exchange:
    call: ToolCall
    result: dict


class ProviderError(Exception):
    """Safe provider failure. Never include a remote response body or credentials."""


class ProviderRateLimit(ProviderError):
    def __init__(self, delay: float) -> None:
        super().__init__(f"The model provider is rate limited. Wait about {ceil(delay)} seconds before resuming.")


class ProviderUnavailable(ProviderError):
    """The provider could not be contacted or had a temporary server failure."""


class ToolProvider(Protocol):
    mode: str

    async def tool_call(self, instructions: str, context: dict, tools: tuple[ToolDefinition, ...],
                        exchanges: tuple[Exchange, ...], timeout: float) -> ToolCall: ...


class ChatCompletionsProvider:
    mode = "live"
    retryable_statuses = {429, 500, 502, 503, 504}

    def __init__(self, base_url: str, api_key: str, model: str, transport: httpx.AsyncBaseTransport | None = None):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self._key = api_key
        self.model = model
        self.transport = transport

    async def _request(self, client: httpx.AsyncClient, payload: dict, timeout: float) -> httpx.Response:
        deadline = monotonic() + timeout
        for attempt in range(3):
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError
            response = await client.post(self.url, headers={"Authorization": "Bearer " + self._key},
                                         json=payload, timeout=remaining)
            if response.status_code not in self.retryable_statuses:
                response.raise_for_status()
                return response
            delay = 0.5 * (2 ** attempt)
            if response.status_code == 429:
                try:
                    retry_after = float(response.headers.get("retry-after", ""))
                    if isfinite(retry_after) and retry_after >= 0:
                        delay = max(delay, retry_after)
                except ValueError:
                    pass
            if attempt == 2 or delay >= deadline - monotonic():
                if response.status_code == 429:
                    raise ProviderRateLimit(delay)
                raise ProviderUnavailable("The model provider is temporarily unavailable. Try resuming shortly.")
            await sleep(delay)
        raise AssertionError("Unreachable retry state")

    async def tool_call(self, instructions, context, tools, exchanges, timeout):
        messages = [{"role": "system", "content": instructions}, {"role": "user", "content": dumps(context)}]
        for item in exchanges:
            call = item.call
            messages += [
                {"role": "assistant", "tool_calls": [{"id": call.id, "type": "function",
                    "function": {"name": call.name, "arguments": call.arguments}}]},
                {"role": "tool", "tool_call_id": call.id, "content": dumps(item.result)},
            ]
        request = {
            "model": self.model, "messages": messages, "parallel_tool_calls": False,
            "tool_choice": {"type": "function", "function": {"name": tools[0].name}} if len(tools) == 1 else "required",
            "tools": [{"type": "function", "function": {"name": tool.name,
                "description": tool.description, "parameters": tool.parameters}} for tool in tools],
        }
        try:
            async with httpx.AsyncClient(timeout=timeout, transport=self.transport, follow_redirects=False) as client:
                response = await self._request(client, request, timeout)
                calls = response.json()["choices"][0]["message"]["tool_calls"]
                if not isinstance(calls, list) or len(calls) != 1 or calls[0]["type"] != "function":
                    raise ValueError
                call = calls[0]
                call_id, name, arguments = call["id"], call["function"]["name"], call["function"]["arguments"]
                if not all(isinstance(value, str) and value for value in (call_id, name)) or not isinstance(arguments, str):
                    raise ValueError
                if len(call_id) > 128 or len(name) > 80 or len(arguments) > 4096:
                    raise ValueError
                return ToolCall(call_id, name, arguments.strip() or "{}")
        except httpx.TimeoutException as exc:
            raise TimeoutError from exc
        except httpx.TransportError as exc:
            raise ProviderUnavailable("Could not connect to the model provider. Try resuming shortly.") from exc
        except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError) as exc:
            raise ProviderError("The model provider did not return a usable tool call.") from exc
