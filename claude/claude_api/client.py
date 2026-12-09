"""
Claude API Client

Provides a client wrapper for interacting with Anthropic's Claude API.
Supports streaming, prompt caching, and error handling with retries.

Public methods that perform HTTP I/O are async so ComfyUI's executor can
interleave concurrent API nodes. The underlying HTTP work uses the synchronous
Anthropic SDK via asyncio.to_thread, releasing the event loop during network I/O.
"""

import asyncio
import functools
import json
import os
import threading
from typing import Dict, Any, Generator, Optional
from anthropic import Anthropic
# Private SDK table, read alongside _calculate_nonstreaming_timeout below so the
# streaming decision is the SDK's own; renaming either fails loudly, at import
# or on the first send, never silently.
from anthropic._constants import MODEL_NONSTREAMING_TOKENS
import configparser

from ..models import (
    CACHE_TTL_OPTIONS,
    DEFAULT_CACHE_TTL,
    DEFAULT_TEXT_MODEL,
    SPEED_OPTIONS,
    STANDARD_SPEED,
    speed_params,
    thinking_off_config,
)


@functools.lru_cache(maxsize=1)
def model_prices() -> Dict[str, Dict[str, float]]:
    """Per-MTok USD prices from pricing.json, keyed by model ID."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pricing.json")
    with open(path) as f:
        return json.load(f)["models"]


def tier_prices(prices: Dict[str, Any], prompt_tokens: int) -> Dict[str, Any]:
    """A model's pricing.json entry, or its long_context rates once the prompt
    (input + cache reads + cache writes) exceeds that tier's threshold."""
    long_context = prices.get("long_context")
    if long_context and prompt_tokens > long_context["above_prompt_tokens"]:
        return long_context
    return prices


def raise_if_truncated(message, max_tokens: int) -> None:
    """Refuse a reply that stopped at max_tokens: its text is cut off, or absent
    when thinking used the whole budget. Usage must be recorded first; the
    tokens were billed either way."""
    if message.stop_reason == "max_tokens":
        raise ValueError(
            f"Claude's reply was cut off at max_tokens={max_tokens} (thinking counts toward it); raise max_tokens"
        )


def raise_if_refused(message) -> None:
    """Refuse a reply Claude's safety classifiers declined (HTTP 200,
    stop_reason "refusal"); its content is empty and reads as "no text block"
    otherwise. Usage must be recorded first; the tokens were billed."""
    if message.stop_reason != "refusal":
        return
    details = getattr(message, "stop_details", None)
    category = getattr(details, "category", None) or "unspecified"
    explanation = getattr(details, "explanation", None) or "no explanation given"
    raise ValueError(f"Claude refused this request (category: {category}): {explanation}")


def response_text(response) -> str:
    """Join the text blocks of a Messages response.

    Thinking-only models return a thinking block ahead of the text, so the
    first block is not necessarily the answer.
    """
    blocks = getattr(response, "content", None) or []
    texts = [block.text for block in blocks if getattr(block, "type", None) == "text"]
    if not texts:
        raise ValueError("Claude returned no text block")
    return "".join(texts)


class ClaudeClient:
    """
    Client for interacting with Claude API.

    Features:
    - API key resolution (ComfyUI Settings → api_key → config.ini)
    - Streaming and non-streaming requests
    - SDK retries (MAX_RETRIES, exponential backoff honouring retry-after) on
      429, 408/409, connection errors and 5xx, for every request path
    - Automatic prompt caching (top-level cache_control, 5m or 1h TTL)
    - Fast mode (speed "fast") on the models that offer it
    - Token usage tracking
    """

    # Default configuration
    DEFAULT_MODEL = DEFAULT_TEXT_MODEL
    # Thinking counts toward max_tokens; 1024 left short prompts cut off before any text.
    DEFAULT_MAX_TOKENS = 8192
    MAX_RETRIES = 2  # SDK retries after the first attempt, for every request path

    # Every offered model (Claude 5 and later) runs adaptive thinking and returns
    # 400 on a non-default temperature/top_p/top_k, so none are ever sent.
    # "summarized" surfaces the thinking text; the API default is "omitted".
    THINKING = {"type": "adaptive", "display": "summarized"}

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = DEFAULT_MODEL,
        enable_streaming: bool = False,
        enable_caching: bool = True,
        config_path: Optional[str] = None,
        speed: str = STANDARD_SPEED,
        cache_ttl: str = DEFAULT_CACHE_TTL,
    ):
        """
        Initialize Claude API client.

        Args:
            api_key: Anthropic API key (optional, will check settings/config)
            model: Claude model to use
            enable_streaming: Enable streaming responses
            enable_caching: Send automatic prompt caching (top-level cache_control)
            config_path: Path to config.ini file
            speed: "standard", or "fast" (checked per request against the
                model the request goes to; see models.FAST_MODELS)
            cache_ttl: Lifetime of a prompt-cache write, "5m" or "1h"; has
                no effect with enable_caching off

        Raises:
            ValueError: An unknown speed or cache_ttl, or no API key found
        """
        if speed not in SPEED_OPTIONS:
            raise ValueError(f"Unknown speed '{speed}'; choose one of: {', '.join(SPEED_OPTIONS)}")
        if cache_ttl not in CACHE_TTL_OPTIONS:
            raise ValueError(f"Unknown cache_ttl '{cache_ttl}'; choose one of: {', '.join(CACHE_TTL_OPTIONS)}")
        self.model = model
        self.speed = speed
        self.cache_ttl = cache_ttl
        self.enable_streaming = enable_streaming
        self.enable_caching = enable_caching

        # Resolve API key from multiple sources
        self.api_key = self._resolve_api_key(api_key, config_path)

        self.client = Anthropic(api_key=self.api_key, max_retries=self.MAX_RETRIES)

        # Track usage statistics. When one client is shared across concurrent
        # nodes these counters are updated from asyncio.to_thread worker threads,
        # so guard the non-atomic += with a lock to avoid lost increments.
        self._usage_lock = threading.Lock()
        self.reset_usage_stats()

    @staticmethod
    def _resolve_api_key(api_key: Optional[str], config_path: Optional[str] = None) -> str:
        """
        Resolve API key from multiple sources in order of priority:
        1. ComfyUI Settings (comfy.settings.json)
        2. Provided api_key parameter
        3. config.ini file

        Args:
            api_key: API key provided directly
            config_path: Path to config.ini

        Returns:
            Resolved API key

        Raises:
            ValueError: If no API key found
        """
        # Priority 1: ComfyUI Settings
        try:
            from ...settings import get_comfy_setting
            settings_key = get_comfy_setting("ERPK.ANTHROPIC_API_KEY")
            if settings_key:
                return settings_key
        except (ImportError, ValueError):
            pass

        # Priority 2: Direct parameter
        if api_key and api_key.strip():
            return api_key.strip()

        # Priority 3: Config file
        if config_path is None:
            # Default to config.ini in same directory as this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(os.path.dirname(current_dir), "config.ini")

        if os.path.exists(config_path):
            config = configparser.ConfigParser()
            config.read(config_path)
            if "claude" in config and "api_key" in config["claude"]:
                return config["claude"]["api_key"]

        raise ValueError(
            "No API key found. Please provide via:\n"
            "1. ComfyUI Settings (Settings > ERPK > API Keys)\n"
            "2. api_key parameter\n"
            "3. config.ini file in claude/ directory"
        )

    def _build_params(
        self,
        messages: list,
        system: Optional[str],
        max_tokens: Optional[int],
        model: Optional[str],
        effort: Optional[str],
        thinking_off: bool,
        kwargs: Dict[str, Any],
    ) -> Dict[str, Any]:
        model = model or self.model
        params = {
            "model": model,
            "max_tokens": max_tokens or self.DEFAULT_MAX_TOKENS,
            "messages": messages,
            "thinking": thinking_off_config(model, effort) if thinking_off else self.THINKING,
        }
        params.update(speed_params(model, self.speed))
        if system:
            params["system"] = system
        if self.enable_caching:
            # Automatic caching: the API places the breakpoint on the last
            # cacheable block. Prompts below the model's minimum are not cached.
            params["cache_control"] = {"type": "ephemeral"}
            if self.cache_ttl != DEFAULT_CACHE_TTL:
                params["cache_control"]["ttl"] = self.cache_ttl
        params.update(kwargs)
        if effort:
            params["output_config"] = {**params.get("output_config", {}), "effort": effort}
        return params

    def _record_usage(self, message) -> None:
        """Add a response's tokens and cost, priced by the model that answered.

        usage.input_tokens excludes cached tokens, which are billed separately:
        cache reads at the hit price, cache creation at the 5-minute or 1-hour
        write price as usage.cache_creation splits it (a response without that
        split wrote with the TTL this client requests). A response that ran
        fast (usage.speed) is priced at the model's fast rates. A model with a
        long-context tier prices the whole response by its total prompt size.
        """
        usage = message.usage
        cache_write = getattr(usage, "cache_creation_input_tokens", None) or 0
        by_ttl = getattr(usage, "cache_creation", None)
        if by_ttl is not None:
            write_5m, write_1h = by_ttl.ephemeral_5m_input_tokens, by_ttl.ephemeral_1h_input_tokens
        elif self.cache_ttl == "1h":
            write_5m, write_1h = 0, cache_write
        else:
            write_5m, write_1h = cache_write, 0
        tokens = {
            "input": usage.input_tokens,
            "output": usage.output_tokens,
            "cache_read": getattr(usage, "cache_read_input_tokens", None) or 0,
            "cache_write_5m": write_5m,
            "cache_write_1h": write_1h,
        }
        fast = getattr(usage, "speed", None) == "fast"
        priced_as = f"{message.model} (fast)" if fast else message.model
        prices = model_prices().get(message.model)
        if prices is not None and fast:
            prices = prices.get("fast")
        with self._usage_lock:
            self.total_input_tokens += tokens["input"]
            self.total_output_tokens += tokens["output"]
            self.cache_read_tokens += tokens["cache_read"]
            self.cache_creation_tokens += cache_write
            if prices is None:
                print(f"[Claude] Warning: no price for model {priced_as!r}; its usage is not costed")
                self.unpriced_models.add(priced_as)
                return
            prices = tier_prices(prices, tokens["input"] + tokens["cache_read"] + cache_write)
            per_mtok = {
                "input": prices["input_price_per_mtok"],
                "output": prices["output_price_per_mtok"],
                "cache_read": prices["cache_read_price_per_mtok"],
                "cache_write_5m": prices["cache_write_5m_price_per_mtok"],
                "cache_write_1h": prices["cache_write_1h_price_per_mtok"],
            }
            cost = {kind: count / 1_000_000 * per_mtok[kind] for kind, count in tokens.items()}
            self.costs_usd["input"] += cost["input"]
            self.costs_usd["output"] += cost["output"]
            self.costs_usd["cache_read"] += cost["cache_read"]
            self.costs_usd["cache_write"] += cost["cache_write_5m"] + cost["cache_write_1h"]
            self.cache_savings_usd += tokens["cache_read"] / 1_000_000 * (per_mtok["input"] - per_mtok["cache_read"])

    def _sdk_requires_streaming(self, params: Dict[str, Any]) -> bool:
        """Whether the SDK would refuse params as a non-streaming request.

        messages.create raises "Streaming is required for operations that may
        take longer than 10 minutes" before any HTTP once it expects the reply
        to run that long (max_tokens above 21,333 on anthropic 2.4.0). Asking
        the SDK's own check keeps the threshold in step with SDK upgrades.
        """
        try:
            self.client._calculate_nonstreaming_timeout(
                params["max_tokens"], MODEL_NONSTREAMING_TOKENS.get(params["model"])
            )
        except ValueError:
            return True
        return False

    def _send_request_sync(
        self,
        messages: list,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
        effort: Optional[str] = None,
        thinking_off: bool = False,
        **kwargs
    ):
        params = self._build_params(messages, system, max_tokens, model, effort, thinking_off, kwargs)
        if self._sdk_requires_streaming(params):
            with self.client.messages.stream(**params) as stream:
                response = stream.get_final_message()
        else:
            response = self.client.messages.create(**params)
        self._record_usage(response)
        raise_if_refused(response)
        raise_if_truncated(response, params["max_tokens"])
        return response

    async def send_request(
        self,
        messages: list,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
        effort: Optional[str] = None,
        thinking_off: bool = False,
        **kwargs
    ):
        """
        Send a request to Claude API (the SDK retries transient errors).

        A max_tokens large enough that the SDK refuses a non-streaming request
        is sent as a stream and collected into the same Message.

        Args:
            messages: List of message dicts with 'role' and 'content'
            system: Optional system prompt
            max_tokens: Maximum tokens to generate (thinking counts toward it)
            model: Override default model
            effort: output_config.effort level; None leaves the model default
            thinking_off: Answer without thinking first, sent as the model's
                own off setting (see models.THINKING_OFF)
            **kwargs: Additional Messages API parameters

        Returns:
            The SDK's Message object

        Raises:
            anthropic.APIError: The SDK's own error, once retries are exhausted
                or immediately for a non-retryable 4xx
            ValueError: The reply stopped at max_tokens, or Claude refused it,
                or (before any request) the model cannot turn thinking off at
                this effort
        """
        return await asyncio.to_thread(
            self._send_request_sync,
            messages,
            system=system,
            max_tokens=max_tokens,
            model=model,
            effort=effort,
            thinking_off=thinking_off,
            **kwargs,
        )

    def send_request_streaming(
        self,
        messages: list,
        system: Optional[str] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
        effort: Optional[str] = None,
        thinking_off: bool = False,
        **kwargs
    ) -> Generator[str, None, None]:
        """
        Send a streaming request to Claude API.

        Takes the same arguments as send_request.

        Yields:
            Text chunks as they arrive (thinking deltas are not yielded)

        Raises:
            anthropic.APIError: The SDK's own error
            ValueError: The reply stopped at max_tokens (after its chunks), or
                Claude refused it, or (before any request) the model cannot
                turn thinking off at this effort
        """
        params = self._build_params(messages, system, max_tokens, model, effort, thinking_off, kwargs)
        with self.client.messages.stream(**params) as stream:
            for text in stream.text_stream:
                yield text
            final = stream.get_final_message()
            self._record_usage(final)
            raise_if_refused(final)
            raise_if_truncated(final, params["max_tokens"])

    def _count_tokens_sync(self, messages: list, system: Optional[str] = None, model: Optional[str] = None) -> int:
        params = {
            "model": model or self.model,
            "messages": messages
        }
        if system:
            params["system"] = system
        return self.client.messages.count_tokens(**params).input_tokens

    async def count_tokens(self, messages: list, system: Optional[str] = None, model: Optional[str] = None) -> int:
        """
        Count tokens in a message list using Anthropic's API (the SDK retries
        transient errors).

        Args:
            messages: List of message dicts
            system: Optional system prompt
            model: Model to count for; None counts with the client's model

        Returns:
            Token count

        Raises:
            anthropic.APIError: The SDK's own error, once retries are exhausted
                or immediately for a non-retryable 4xx
        """
        return await asyncio.to_thread(self._count_tokens_sync, messages, system, model)

    def get_usage_stats(self) -> Dict[str, Any]:
        """
        Get cumulative token usage and cost, each response priced by its own model.

        Returns:
            Dict with token counts, USD costs (rounded to 4 places) and any
            models that answered but have no entry in pricing.json
        """
        with self._usage_lock:
            costs = dict(self.costs_usd)
            return {
                "input_tokens": self.total_input_tokens,
                "output_tokens": self.total_output_tokens,
                "cache_read_tokens": self.cache_read_tokens,
                "cache_creation_tokens": self.cache_creation_tokens,
                "input_cost_usd": round(costs["input"], 4),
                "output_cost_usd": round(costs["output"], 4),
                "cache_read_cost_usd": round(costs["cache_read"], 4),
                "cache_write_cost_usd": round(costs["cache_write"], 4),
                "total_cost_usd": round(sum(costs.values()), 4),
                "cache_savings_usd": round(self.cache_savings_usd, 4),
                "unpriced_models": sorted(self.unpriced_models),
            }

    def reset_usage_stats(self):
        """Reset token usage statistics."""
        with self._usage_lock:
            self.total_input_tokens = 0
            self.total_output_tokens = 0
            self.cache_read_tokens = 0
            self.cache_creation_tokens = 0
            self.costs_usd = {"input": 0.0, "output": 0.0, "cache_read": 0.0, "cache_write": 0.0}
            self.cache_savings_usd = 0.0
            self.unpriced_models = set()
