# ABOUTME: Verifies the Messages API requests ClaudeClient builds, through the real Anthropic SDK.
# ABOUTME: Covers sampling params, thinking, effort, fast mode, prompt caching and its TTL, costing, token counting and errors.

"""
Facts these tests encode, each from Anthropic, not from our code:
- Every offered model (Claude 5 and later) returns 400 on a non-default
  temperature/top_p/top_k (measured 2026-10-01 on sonnet-5-5; model pages), and
  anthropic>=1.0 removed those kwargs from messages.create (MIGRATION.md).
- Effort goes in output_config.effort (build-with-claude/effort).
- Automatic prompt caching is a top-level cache_control={"type": "ephemeral"}
  (pricing / prompt-caching docs); the 2024 prompt-caching beta header is obsolete.
- Token counting is GA at POST /v1/messages/count_tokens.
- speed "fast" and cache_control.ttl "1h" are Messages body fields (anthropic
  2.4.0 MessageCreateParams.speed, CacheControlEphemeralParam.ttl).
"""

import asyncio

import anthropic
import pytest

from claude.models import TEXT_MODELS
from tests.claude_wire import Wire, error_body, message_body

ADAPTIVE = {"type": "adaptive", "display": "summarized"}
USER = [{"role": "user", "content": "hi"}]


def _client(monkeypatch, wire, **kwargs):
    wire.install(monkeypatch)
    from claude.claude_api.client import ClaudeClient
    return ClaudeClient(api_key="test-key", **kwargs)


def _stream(client, **kwargs):
    return "".join(client.send_request_streaming(messages=USER, **kwargs))


# --- Sampling params and thinking --------------------------------------------


@pytest.mark.parametrize("model", TEXT_MODELS)
def test_request_has_no_sampling_params_and_adaptive_thinking(monkeypatch, model):
    wire = Wire()
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, model=model))
    body = wire.bodies[-1]
    assert body["model"] == model
    assert not {"temperature", "top_p", "top_k"} & set(body)
    assert body["thinking"] == ADAPTIVE


@pytest.mark.parametrize("model", TEXT_MODELS)
def test_streaming_request_has_no_sampling_params_and_adaptive_thinking(monkeypatch, model):
    wire = Wire()
    client = _client(monkeypatch, wire)
    assert _stream(client, model=model) == "ok"
    body = wire.bodies[-1]
    assert body["stream"] is True
    assert not {"temperature", "top_p", "top_k"} & set(body)
    assert body["thinking"] == ADAPTIVE


# --- Effort ------------------------------------------------------------------


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_effort_is_sent_in_output_config(monkeypatch, effort):
    wire = Wire()
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, effort=effort))
    assert wire.bodies[-1]["output_config"] == {"effort": effort}


def test_no_effort_sends_no_output_config(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, effort=None))
    assert "output_config" not in wire.bodies[-1]


def test_effort_merges_with_a_caller_output_format(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire)
    fmt = {"type": "json_schema", "schema": {"type": "object"}}
    asyncio.run(client.send_request(messages=USER, effort="low", output_config={"format": fmt}))
    assert wire.bodies[-1]["output_config"] == {"format": fmt, "effort": "low"}


# --- Thinking off ---------------------------------------------------------------
# Which request turns thinking off, per model, and which efforts it rejects:
# - MEASURED 2026-11-18 (model-study anthropic_probes.json and
#   claude_thinking_off_probes.json): Haiku 5.5, Sonnet 5 and Opus 5 accept
#   {"type": "disabled"}; Sonnet 5.5 rejects it and accepts {"type": "between_tools"};
#   Opus 5.5 rejects both. Effort xhigh and max return 400 with thinking off on
#   Sonnet 5.5, Opus 5 and Haiku 5.5; Sonnet 5 answered 200 at both.
#   GET /v1/models thinking.types agrees for all five.
# - READ build-with-claude/thinking-troubleshooting, 2026-11-18: Fable 5.2,
#   Fable 5.1 and Fable 5 reject "disabled" (adaptive only, always on). This
#   organization's key cannot reach any Fable model, so that part is unmeasured.

OFF_ACCEPTED = (
    [("claude-sonnet-5-5", effort, {"type": "between_tools"}) for effort in (None, "low", "medium", "high")]
    + [("claude-sonnet-5", effort, {"type": "disabled"}) for effort in (None, "low", "medium", "high", "xhigh", "max")]
    + [("claude-opus-5", effort, {"type": "disabled"}) for effort in (None, "low", "medium", "high")]
    + [("claude-haiku-5-5", effort, {"type": "disabled"}) for effort in (None, "low", "medium", "high")]
)
ALWAYS_THINKS = ("claude-opus-5-5", "claude-fable-5-2", "claude-fable-5-1", "claude-fable-5")
OFF_EFFORT_REJECTED = [
    (model, effort)
    for model in ("claude-sonnet-5-5", "claude-opus-5", "claude-haiku-5-5")
    for effort in ("xhigh", "max")
]


@pytest.mark.parametrize("model,effort,expected", OFF_ACCEPTED)
def test_thinking_off_sends_the_models_own_off_setting(monkeypatch, model, effort, expected):
    wire = Wire()
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, model=model, effort=effort, thinking_off=True))
    body = wire.bodies[-1]
    assert body["thinking"] == expected
    assert body.get("output_config", {}).get("effort") == effort


def test_thinking_off_streams_the_models_own_off_setting(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire)
    assert _stream(client, model="claude-sonnet-5-5", effort="low", thinking_off=True) == "ok"
    assert wire.bodies[-1]["thinking"] == {"type": "between_tools"}


def test_thinking_off_follows_the_clients_model_without_an_override(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, model="claude-haiku-5-5")
    asyncio.run(client.send_request(messages=USER, thinking_off=True))
    assert wire.bodies[-1]["thinking"] == {"type": "disabled"}


@pytest.mark.parametrize("model", ALWAYS_THINKS)
def test_thinking_off_on_a_model_that_always_thinks_raises_before_any_request(monkeypatch, model):
    wire = Wire()
    client = _client(monkeypatch, wire)
    with pytest.raises(ValueError, match=f"{model} cannot turn thinking off"):
        asyncio.run(client.send_request(messages=USER, model=model, thinking_off=True))
    with pytest.raises(ValueError, match=f"{model} cannot turn thinking off"):
        _stream(client, model=model, thinking_off=True)
    assert wire.requests == []


def test_thinking_off_on_the_clients_always_thinking_model_raises(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, model="claude-opus-5-5")
    with pytest.raises(ValueError, match="claude-opus-5-5 cannot turn thinking off"):
        asyncio.run(client.send_request(messages=USER, thinking_off=True))
    assert wire.requests == []


@pytest.mark.parametrize("model,effort", OFF_EFFORT_REJECTED)
def test_thinking_off_above_high_effort_raises_before_any_request(monkeypatch, model, effort):
    wire = Wire()
    client = _client(monkeypatch, wire)
    with pytest.raises(ValueError, match=f"{model} rejects effort '{effort}' with thinking off"):
        asyncio.run(client.send_request(messages=USER, model=model, effort=effort, thinking_off=True))
    assert wire.requests == []


def test_streaming_sends_effort(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire)
    _stream(client, effort="medium")
    assert wire.bodies[-1]["output_config"] == {"effort": "medium"}


# --- Prompt caching ----------------------------------------------------------


def test_caching_enabled_sends_top_level_cache_control(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_caching=True)
    asyncio.run(client.send_request(messages=USER))
    _stream(client)
    for body in wire.bodies:
        assert body["cache_control"] == {"type": "ephemeral"}


def test_caching_disabled_sends_no_cache_control(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_caching=False)
    asyncio.run(client.send_request(messages=USER))
    _stream(client)
    for body in wire.bodies:
        assert "cache_control" not in body


def test_no_obsolete_prompt_caching_beta_header(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_caching=True)
    asyncio.run(client.send_request(messages=USER))
    assert "anthropic-beta" not in wire.requests[-1].headers


def test_cache_tokens_are_tracked(monkeypatch):
    usage = {"input_tokens": 3, "output_tokens": 5,
             "cache_read_input_tokens": 700, "cache_creation_input_tokens": 900}
    wire = Wire((200, message_body(usage=usage)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    stats = client.get_usage_stats()
    assert stats["cache_read_tokens"] == 700
    assert stats["cache_creation_tokens"] == 900


# --- Token counting ----------------------------------------------------------


def test_count_tokens_uses_the_ga_endpoint(monkeypatch):
    wire = Wire((200, {"input_tokens": 42}))
    client = _client(monkeypatch, wire, model="claude-opus-5")
    assert asyncio.run(client.count_tokens(USER, system="be brief")) == 42
    request = wire.requests[-1]
    assert request.url.path == "/v1/messages/count_tokens"
    assert "beta" not in str(request.url)
    body = wire.bodies[-1]
    assert body["model"] == "claude-opus-5"
    assert body["system"] == "be brief"


# --- Errors reach the caller as the SDK's own exception -----------------------


def test_bad_request_raises_the_sdk_error(monkeypatch):
    wire = Wire(error_body(400, "invalid_request_error", "`temperature` is deprecated for this model."))
    client = _client(monkeypatch, wire)
    with pytest.raises(anthropic.BadRequestError, match="temperature` is deprecated"):
        asyncio.run(client.send_request(messages=USER))
    assert len(wire.requests) == 1, "a 4xx must not be retried"


def test_exhausted_rate_limit_retries_raise_the_last_error(monkeypatch):
    wire = Wire(error_body(429, "rate_limit_error", "slow down"))
    client = _client(monkeypatch, wire)
    with pytest.raises(anthropic.RateLimitError, match="slow down"):
        asyncio.run(client.send_request(messages=USER))
    assert len(wire.requests) == client.MAX_RETRIES + 1


def test_rate_limit_then_success_returns_the_reply(monkeypatch):
    wire = Wire(error_body(429, "rate_limit_error", "slow down"), (200, message_body(text="after retry")))
    client = _client(monkeypatch, wire)
    response = asyncio.run(client.send_request(messages=USER))
    assert response.content[-1].text == "after retry"
    assert len(wire.requests) == 2


def test_streaming_rate_limit_is_retried(monkeypatch):
    # The retry must live in the SDK: the streaming and count_tokens paths
    # call it directly and had no retry of their own.
    wire = Wire(error_body(429, "rate_limit_error", "slow down"), (200, message_body(text="after retry")))
    client = _client(monkeypatch, wire)
    assert _stream(client) == "after retry"
    assert len(wire.requests) == 2


def test_server_error_is_retried_on_count_tokens(monkeypatch):
    wire = Wire(error_body(500, "api_error", "boom"), (200, {"input_tokens": 7}))
    client = _client(monkeypatch, wire)
    assert asyncio.run(client.count_tokens(messages=USER)) == 7
    assert len(wire.requests) == 2


def test_count_tokens_error_raises_the_sdk_error(monkeypatch):
    # Measured 2026-11-18: count_tokens on claude-fable-5-2 returns this 400 on
    # an organization without data retention. A guessed count would hide it.
    wire = Wire(error_body(400, "invalid_request_error",
                           "In order to access this model, your organization or workspace must have data retention enabled."))
    client = _client(monkeypatch, wire)
    with pytest.raises(anthropic.BadRequestError, match="data retention enabled"):
        asyncio.run(client.count_tokens(messages=USER, model="claude-fable-5-2"))
    assert len(wire.requests) == 1


def test_streaming_error_raises_the_sdk_error(monkeypatch):
    wire = Wire(error_body(400, "invalid_request_error", "bad stream"))
    client = _client(monkeypatch, wire)
    with pytest.raises(anthropic.BadRequestError, match="bad stream"):
        _stream(client)


# --- Usage cost is priced by the model that answered ---------------------------
# Expected prices are Anthropic's published per-MTok rates (about-claude/pricing,
# read 2026-10-01, Sonnet 5.5 cache hit re-read 2026-10-14): base input / 5m
# cache write / cache hit / output.
#   Sonnet 5.5: $2 / $2.50 / $0.10 / $10      Opus 5: $5 / $6.25 / $0.50 / $25

MTOK = 1_000_000
ONE_MTOK_EACH = {"input_tokens": MTOK, "output_tokens": MTOK,
                 "cache_read_input_tokens": MTOK, "cache_creation_input_tokens": MTOK}


def test_usage_cost_uses_the_answering_models_prices(monkeypatch):
    wire = Wire((200, message_body(model="claude-sonnet-5-5", usage=ONE_MTOK_EACH)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    stats = client.get_usage_stats()
    assert stats["input_cost_usd"] == 2.0
    assert stats["output_cost_usd"] == 10.0
    # Sonnet 5.5 cache hits are $0.10/MTok (pricing page footnote 2, 2026-10-14).
    assert stats["cache_read_cost_usd"] == 0.1
    assert stats["cache_write_cost_usd"] == 2.5
    assert stats["total_cost_usd"] == 14.6
    assert stats["cache_savings_usd"] == 1.9


def test_usage_cost_sums_calls_on_different_models(monkeypatch):
    usage = {"input_tokens": MTOK, "output_tokens": MTOK,
             "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    wire = Wire((200, message_body(model="claude-sonnet-5-5", usage=usage)),
                (200, message_body(model="claude-opus-5", usage=usage)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    _stream(client, model="claude-opus-5")
    stats = client.get_usage_stats()
    assert stats["input_cost_usd"] == 7.0
    assert stats["output_cost_usd"] == 35.0
    assert stats["total_cost_usd"] == 42.0


def test_usage_from_an_unpriced_model_is_reported_not_guessed(monkeypatch):
    wire = Wire((200, message_body(model="claude-unknown-9", usage=ONE_MTOK_EACH)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    stats = client.get_usage_stats()
    assert stats["total_cost_usd"] == 0.0
    assert stats["unpriced_models"] == ["claude-unknown-9"]
    assert stats["input_tokens"] == MTOK


def test_reset_clears_cost(monkeypatch):
    wire = Wire((200, message_body(usage=ONE_MTOK_EACH)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    client.reset_usage_stats()
    stats = client.get_usage_stats()
    assert stats["total_cost_usd"] == 0.0
    assert stats["input_tokens"] == 0


# --- Haiku 5.5 long-context tier ------------------------------------------------
# about-claude/pricing "Long context pricing", read 2026-10-14: a Haiku 5.5
# request whose prompt (input + cache reads + cache writes) is over 100,000
# tokens is billed entirely at the long-context rates.
#   up to 100K: $0.10 in / $0.125 5m write / $0.01 cache hit / $0.50 out
#   over 100K:  $0.50 in / $0.625 5m write / $0.05 cache hit / $2.50 out


def _haiku_stats(monkeypatch, input_tokens, cache_read, cache_write, output_tokens):
    usage = {"input_tokens": input_tokens, "output_tokens": output_tokens,
             "cache_read_input_tokens": cache_read, "cache_creation_input_tokens": cache_write}
    wire = Wire((200, message_body(model="claude-haiku-5-5", usage=usage)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    return client.get_usage_stats()


def test_haiku_prompt_of_exactly_100k_tokens_is_billed_at_base_rates(monkeypatch):
    # 42,000 + 50,000 + 8,000 = 100,000 prompt tokens.
    stats = _haiku_stats(monkeypatch, 42_000, 50_000, 8_000, 2_000)
    assert stats["input_cost_usd"] == 0.0042     # 42,000 x $0.10/M
    assert stats["cache_read_cost_usd"] == 0.0005  # 50,000 x $0.01/M
    assert stats["cache_write_cost_usd"] == 0.001  # 8,000 x $0.125/M
    assert stats["output_cost_usd"] == 0.001     # 2,000 x $0.50/M
    assert stats["total_cost_usd"] == 0.0067
    assert stats["cache_savings_usd"] == 0.0045  # 50,000 x ($0.10 - $0.01)/M


def test_haiku_prompt_of_100001_tokens_is_billed_at_long_context_rates(monkeypatch):
    # 42,001 + 50,000 + 8,000 = 100,001 prompt tokens.
    stats = _haiku_stats(monkeypatch, 42_001, 50_000, 8_000, 2_000)
    assert stats["input_cost_usd"] == 0.021      # 42,001 x $0.50/M = 0.0210005
    assert stats["cache_read_cost_usd"] == 0.0025  # 50,000 x $0.05/M
    assert stats["cache_write_cost_usd"] == 0.005  # 8,000 x $0.625/M
    assert stats["output_cost_usd"] == 0.005     # 2,000 x $2.50/M
    assert stats["total_cost_usd"] == 0.0335
    assert stats["cache_savings_usd"] == 0.0225  # 50,000 x ($0.50 - $0.05)/M


def test_haiku_cache_tokens_count_toward_the_long_context_threshold(monkeypatch):
    # input_tokens alone (42,000) is far below 100K; the cache read tips it over.
    stats = _haiku_stats(monkeypatch, 42_000, 50_001, 8_000, 2_000)
    assert stats["input_cost_usd"] == 0.021      # 42,000 x $0.50/M
    assert stats["output_cost_usd"] == 0.005     # 2,000 x $2.50/M


def test_long_prompts_on_other_models_keep_flat_rates(monkeypatch):
    # Only Haiku 5.5 has a long-context tier ("Claude 4.6 and later models
    # (except Claude Haiku 5.5) include the full 1M token context window at
    # standard pricing").
    usage = {"input_tokens": 200_000, "output_tokens": 0,
             "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    wire = Wire((200, message_body(model="claude-sonnet-5-5", usage=usage)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER))
    assert client.get_usage_stats()["input_cost_usd"] == 0.4  # 200,000 x $2/M


# --- Refusals and retries ------------------------------------------------------
# A safety-classifier decline is HTTP 200 with stop_reason "refusal" and a
# stop_details {type, category, explanation} block (handling-stop-reasons docs).

REFUSED = message_body(text=None, thinking=None, stop_reason="refusal",
                       stop_details={"type": "refusal", "category": "cyber", "explanation": "Declined."})


def test_refusal_raises_with_its_category(monkeypatch):
    client = _client(monkeypatch, Wire((200, REFUSED)))
    with pytest.raises(ValueError, match="^Claude refused this request \\(category: cyber\\): Declined\\.$"):
        asyncio.run(client.send_request(messages=USER))


def test_streaming_refusal_raises_with_its_category(monkeypatch):
    client = _client(monkeypatch, Wire((200, REFUSED)))
    with pytest.raises(ValueError, match="^Claude refused this request \\(category: cyber\\): Declined\\.$"):
        _stream(client)


def test_retries_live_in_the_sdk_so_every_path_gets_them():
    # The SDK's 2 retries used to stack under a client-side 3-attempt loop
    # (up to 9 HTTP attempts per 429) that covered non-streaming calls only.
    from claude.claude_api.client import ClaudeClient
    client = ClaudeClient(api_key="test-key")
    assert client.client.max_retries == client.MAX_RETRIES == 2


def test_default_max_tokens_leaves_room_for_thinking():
    # Thinking counts toward max_tokens; at 1024 short prompts hit the
    # truncation error before any text is written.
    from claude.claude_api.client import ClaudeClient
    assert ClaudeClient.DEFAULT_MAX_TOKENS == 8192


# --- Large max_tokens on a non-streaming send -----------------------------------
# anthropic 2.4.0 refuses a non-streaming request before any HTTP when it
# expects it to run past 10 minutes (3600 * max_tokens / 128000 > 600), with
# "Streaming is required for operations that may take longer than 10 minutes".
# Measured 2026-11-03: max_tokens=21333 was sent, 21334 raised. The API itself
# accepts up to 128000 (128001 returned 400).


def test_max_tokens_128000_is_streamed_and_returns_the_message(monkeypatch):
    wire = Wire((200, message_body(text="long answer")))
    client = _client(monkeypatch, wire)
    response = asyncio.run(client.send_request(messages=USER, max_tokens=128_000))
    from claude.claude_api.client import response_text
    assert response_text(response) == "long answer"
    body = wire.bodies[-1]
    assert body["stream"] is True
    assert body["max_tokens"] == 128_000
    assert client.get_usage_stats()["output_tokens"] == 5


@pytest.mark.parametrize("max_tokens, streamed", [(21_333, False), (21_334, True)])
def test_streaming_starts_where_the_sdk_refuses_a_non_streaming_send(monkeypatch, max_tokens, streamed):
    wire = Wire()
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, max_tokens=max_tokens))
    assert wire.bodies[-1].get("stream", False) is streamed


def test_internally_streamed_reply_cut_off_at_max_tokens_raises(monkeypatch):
    wire = Wire((200, message_body(text="A half-writ", stop_reason="max_tokens")))
    client = _client(monkeypatch, wire)
    with pytest.raises(ValueError, match="^Claude's reply was cut off at max_tokens=128000"):
        asyncio.run(client.send_request(messages=USER, max_tokens=128_000))
    assert client.get_usage_stats()["output_tokens"] == 5


def test_internally_streamed_refusal_raises_with_its_category(monkeypatch):
    client = _client(monkeypatch, Wire((200, REFUSED)))
    with pytest.raises(ValueError, match="^Claude refused this request \\(category: cyber\\): Declined\\.$"):
        asyncio.run(client.send_request(messages=USER, max_tokens=128_000))


# --- Fast mode ---------------------------------------------------------------
# Which models take speed "fast" on the Messages API without a beta header:
# - MEASURED 2026-12-09 (model-study-2026-12-09 anthropic_probes.jsonl):
#   claude-opus-5-5 returned 200 with usage.speed "fast" (L38); claude-sonnet-5-5,
#   claude-sonnet-5 and claude-haiku-5-5 returned 400 "does not support the
#   `speed` parameter" (L7, L22, L67); claude-opus-5 returned 400 asking for the
#   fast-mode-2026-02-01 beta header (L53), and with the header 429 because this
#   organization's fast-mode limit is 0 (L122).
# - READ build-with-claude/fast-mode, 2026-12-09: claude-fable-5-2 is Available
#   on the Claude API; no other Fable model is listed. Unmeasured: this
#   organization cannot call Fable.

FAST_MODELS = ("claude-opus-5-5", "claude-fable-5-2")
NOT_FAST_MODELS = ("claude-sonnet-5-5", "claude-sonnet-5", "claude-opus-5",
                   "claude-fable-5-1", "claude-fable-5", "claude-haiku-5-5")


def _fast_refusal(model):
    return (f"speed 'fast' is not available on {model}. Models that accept it: "
            f"claude-opus-5-5, claude-fable-5-2. Set speed to standard or pick one of those models")


def test_fast_and_slow_lists_cover_every_offered_model():
    assert sorted(FAST_MODELS + NOT_FAST_MODELS) == sorted(TEXT_MODELS)


@pytest.mark.parametrize("model", FAST_MODELS)
def test_fast_speed_is_sent_on_a_model_with_fast_mode(monkeypatch, model):
    wire = Wire()
    client = _client(monkeypatch, wire, speed="fast")
    asyncio.run(client.send_request(messages=USER, model=model))
    _stream(client, model=model)
    for body in wire.bodies:
        assert body["speed"] == "fast"
    assert "anthropic-beta" not in wire.requests[-1].headers


@pytest.mark.parametrize("model", TEXT_MODELS)
def test_standard_speed_sends_no_speed_field(monkeypatch, model):
    wire = Wire()
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, model=model))
    _stream(client, model=model)
    for body in wire.bodies:
        assert "speed" not in body


@pytest.mark.parametrize("model", NOT_FAST_MODELS)
def test_fast_on_a_model_without_fast_mode_raises_before_any_request(monkeypatch, model):
    wire = Wire()
    client = _client(monkeypatch, wire, speed="fast")
    with pytest.raises(ValueError) as raised:
        asyncio.run(client.send_request(messages=USER, model=model))
    assert str(raised.value) == _fast_refusal(model)
    with pytest.raises(ValueError) as raised:
        _stream(client, model=model)
    assert str(raised.value) == _fast_refusal(model)
    assert wire.requests == []
    assert client.get_usage_stats()["total_cost_usd"] == 0.0


def test_fast_is_checked_against_the_per_request_model_override(monkeypatch):
    # A node's model widget overrides the client's model, so the check must
    # read the model the request goes to.
    wire = Wire()
    client = _client(monkeypatch, wire, model="claude-sonnet-5-5", speed="fast")
    asyncio.run(client.send_request(messages=USER, model="claude-opus-5-5"))
    assert wire.bodies[-1]["speed"] == "fast"
    with pytest.raises(ValueError) as raised:
        asyncio.run(client.send_request(messages=USER))
    assert str(raised.value) == _fast_refusal("claude-sonnet-5-5")
    assert len(wire.requests) == 1


def test_unknown_speed_is_refused():
    from claude.claude_api.client import ClaudeClient
    with pytest.raises(ValueError) as raised:
        ClaudeClient(api_key="test-key", speed="turbo")
    assert str(raised.value) == "Unknown speed 'turbo'; choose one of: standard, fast"


# --- One-hour cache TTL ---------------------------------------------------------
# cache_control.ttl takes "5m" (the default) or "1h" (anthropic 2.4.0
# CacheControlEphemeralParam; about-claude/pricing). Top-level cache_control
# with ttl 1h returned 200 on all five callable models (MEASURED 2026-12-09,
# L15, L30, L45, L59, L76).


def test_one_hour_ttl_is_sent_in_cache_control(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_caching=True, cache_ttl="1h")
    asyncio.run(client.send_request(messages=USER))
    _stream(client)
    for body in wire.bodies:
        assert body["cache_control"] == {"type": "ephemeral", "ttl": "1h"}


def test_one_hour_ttl_without_caching_sends_no_cache_control(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_caching=False, cache_ttl="1h")
    asyncio.run(client.send_request(messages=USER))
    _stream(client)
    for body in wire.bodies:
        assert "cache_control" not in body


def test_unknown_cache_ttl_is_refused():
    from claude.claude_api.client import ClaudeClient
    with pytest.raises(ValueError) as raised:
        ClaudeClient(api_key="test-key", cache_ttl="24h")
    assert str(raised.value) == "Unknown cache_ttl '24h'; choose one of: 5m, 1h"


# --- Fast mode and 1h cache writes are costed at their own prices ---------------
# READ about-claude/pricing, 2026-12-09:
# - Fast mode input / output per MTok: Opus 5.5 $8 / $40, Fable 5.2 $16 / $80.
#   "Prompt caching multipliers apply on top of fast mode pricing": cache hits
#   0.05x input on Opus 5.5 and 0.025x on Fable 5.2, 5m writes 1.25x, 1h
#   writes 2x. So fast cache hits are $0.40 on both, 5m writes $10 / $20 and
#   1h writes $16 / $32.
# - 1h cache writes per MTok: Sonnet 5.5 $4, Sonnet 5 $4, Opus 5.5 $8, Opus 5
#   $10, Fable 5.2 $16, Fable 5.1 $20, Fable 5 $20, Haiku 5.5 $0.20 (prompts
#   over 100,000 tokens $1).
# usage.speed reports the speed a response ran at; usage.cache_creation splits
# cache_creation_input_tokens into ephemeral_5m_input_tokens and
# ephemeral_1h_input_tokens (anthropic 2.4.0 Usage, CacheCreation).


def _usage(input_tokens=0, output_tokens=0, cache_read=0, write_5m=0, write_1h=0, speed=None):
    usage = {"input_tokens": input_tokens, "output_tokens": output_tokens,
             "cache_read_input_tokens": cache_read, "cache_creation_input_tokens": write_5m + write_1h,
             "cache_creation": {"ephemeral_5m_input_tokens": write_5m, "ephemeral_1h_input_tokens": write_1h}}
    if speed is not None:
        usage["speed"] = speed
    return usage


FAST_PRICES = {
    # model: (input, output, cache hit, 5m write, 1h write) per MTok
    "claude-opus-5-5": (8.0, 40.0, 0.4, 10.0, 16.0),
    "claude-fable-5-2": (16.0, 80.0, 0.4, 20.0, 32.0),
}


@pytest.mark.parametrize("model", FAST_MODELS)
@pytest.mark.parametrize("path", ["create", "stream", "internal_stream"])
def test_fast_response_is_costed_at_fast_prices(monkeypatch, model, path):
    usage = _usage(MTOK, MTOK, MTOK, MTOK, MTOK, speed="fast")
    wire = Wire((200, message_body(model=model, usage=usage)))
    client = _client(monkeypatch, wire, speed="fast", cache_ttl="1h")
    if path == "create":
        asyncio.run(client.send_request(messages=USER, model=model))
    elif path == "stream":
        _stream(client, model=model)
    else:
        asyncio.run(client.send_request(messages=USER, model=model, max_tokens=128_000))
        assert wire.bodies[-1]["stream"] is True
    input_price, output_price, hit, write_5m, write_1h = FAST_PRICES[model]
    assert client.costs_usd == {"input": input_price, "output": output_price,
                                "cache_read": hit, "cache_write": write_5m + write_1h}
    assert client.cache_savings_usd == input_price - hit


def test_standard_response_on_a_fast_capable_model_keeps_standard_prices(monkeypatch):
    # Opus 5.5 standard: $4 in / $20 out / $0.20 hit / $5 5m write.
    usage = _usage(MTOK, MTOK, MTOK, MTOK, speed="standard")
    wire = Wire((200, message_body(model="claude-opus-5-5", usage=usage)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, model="claude-opus-5-5"))
    assert client.costs_usd == {"input": 4.0, "output": 20.0, "cache_read": 0.2, "cache_write": 5.0}


def test_fast_response_from_a_model_with_no_fast_price_is_reported_not_guessed(monkeypatch):
    usage = _usage(MTOK, MTOK, speed="fast")
    wire = Wire((200, message_body(model="claude-opus-5", usage=usage)))
    client = _client(monkeypatch, wire)
    asyncio.run(client.send_request(messages=USER, model="claude-opus-5"))
    stats = client.get_usage_stats()
    assert stats["total_cost_usd"] == 0.0
    assert stats["unpriced_models"] == ["claude-opus-5 (fast)"]
    assert stats["input_tokens"] == MTOK


ONE_HOUR_WRITE_PRICES = {
    "claude-sonnet-5-5": 4.0,
    "claude-sonnet-5": 4.0,
    "claude-opus-5-5": 8.0,
    "claude-opus-5": 10.0,
    "claude-fable-5-2": 16.0,
    "claude-fable-5-1": 20.0,
    "claude-fable-5": 20.0,
    "claude-haiku-5-5": 0.2,
}


def test_one_hour_write_prices_cover_every_offered_model():
    assert set(ONE_HOUR_WRITE_PRICES) == set(TEXT_MODELS)


@pytest.mark.parametrize("model", TEXT_MODELS)
@pytest.mark.parametrize("path", ["create", "stream"])
def test_one_hour_cache_write_is_costed_at_the_1h_price(monkeypatch, model, path):
    # 100,000 tokens keeps Haiku 5.5 at its base tier.
    wire = Wire((200, message_body(model=model, usage=_usage(write_1h=100_000))))
    client = _client(monkeypatch, wire, cache_ttl="1h")
    if path == "create":
        asyncio.run(client.send_request(messages=USER, model=model))
    else:
        _stream(client, model=model)
    assert client.costs_usd["cache_write"] == pytest.approx(ONE_HOUR_WRITE_PRICES[model] / 10, abs=1e-12)


def test_haiku_one_hour_write_over_100k_tokens_is_costed_at_the_long_context_price(monkeypatch):
    # 100,001 tokens x $1/M.
    wire = Wire((200, message_body(model="claude-haiku-5-5", usage=_usage(write_1h=100_001))))
    client = _client(monkeypatch, wire, cache_ttl="1h")
    asyncio.run(client.send_request(messages=USER, model="claude-haiku-5-5"))
    assert client.costs_usd["cache_write"] == pytest.approx(0.100001, abs=1e-12)


def test_a_response_with_both_ttls_costs_each_at_its_own_price(monkeypatch):
    # Sonnet 5.5: 600,000 x $2.50/M + 400,000 x $4/M.
    usage = _usage(write_5m=600_000, write_1h=400_000)
    wire = Wire((200, message_body(model="claude-sonnet-5-5", usage=usage)))
    client = _client(monkeypatch, wire, cache_ttl="1h")
    asyncio.run(client.send_request(messages=USER))
    assert client.costs_usd["cache_write"] == pytest.approx(3.1, abs=1e-12)
    assert client.get_usage_stats()["cache_creation_tokens"] == 1_000_000


def test_cache_write_without_a_ttl_breakdown_is_costed_at_the_ttl_requested(monkeypatch):
    # No usage.cache_creation: the write used the TTL the request asked for.
    usage = {"input_tokens": 0, "output_tokens": 0,
             "cache_read_input_tokens": 0, "cache_creation_input_tokens": MTOK}
    wire = Wire((200, message_body(model="claude-sonnet-5-5", usage=usage)))
    client = _client(monkeypatch, wire, cache_ttl="1h")
    asyncio.run(client.send_request(messages=USER))
    assert client.costs_usd["cache_write"] == 4.0
