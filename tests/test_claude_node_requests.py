# ABOUTME: Runs each Claude node that sends a Messages request through the real SDK and an in-process transport.
# ABOUTME: Asserts what each node actually puts on the wire for its widget values.

import asyncio

import pytest
import torch

from tests.claude_wire import Wire, message_body

SAMPLING = {"temperature", "top_p", "top_k"}


def _client(monkeypatch, wire, **kwargs):
    wire.install(monkeypatch)
    from claude.claude_api.client import ClaudeClient
    return ClaudeClient(api_key="test-key", **kwargs)


def _image():
    return torch.zeros((1, 8, 8, 3), dtype=torch.float32)


def _run_text_generation(client, **widgets):
    from claude.text_generation import ClaudeTextGeneration
    return asyncio.run(ClaudeTextGeneration.execute(prompt="hi", client=client, **widgets)).args[0]


def _run_conversation(client, **widgets):
    from claude.conversation import ClaudeConversation
    return asyncio.run(ClaudeConversation.execute(prompt="hi", client=client, **widgets)).args[0]


def _run_prompt_enhancer(client, **widgets):
    from claude.prompt_enhancer import ClaudePromptEnhancer
    return asyncio.run(ClaudePromptEnhancer.execute(prompt="a cat", client=client, **widgets)).args[0]


def _run_vision(client, **widgets):
    from claude.vision_analysis import ClaudeVisionAnalysis
    return asyncio.run(ClaudeVisionAnalysis.execute(image=_image(), question="what?", client=client, **widgets)).args[0]


TEXT_NODES = {
    "ClaudeTextGeneration": _run_text_generation,
    "ClaudeConversation": _run_conversation,
    "ClaudePromptEnhancer": _run_prompt_enhancer,
    "ClaudeVisionAnalysis": _run_vision,
}


@pytest.mark.parametrize("node", TEXT_NODES)
def test_temperature_widget_is_not_sent(monkeypatch, node):
    # Every offered model returns 400 on a non-default temperature, and
    # anthropic>=1.0 rejects the kwarg outright, so the widget must be ignored.
    wire = Wire()
    widgets = {} if node == "ClaudeVisionAnalysis" else {"temperature": 0.3}
    assert TEXT_NODES[node](_client(monkeypatch, wire), **widgets) == "ok"
    assert not SAMPLING & set(wire.bodies[-1])


# --- ClaudeStructuredOutput --------------------------------------------------
# Forced tool_choice returns 400 "tool_choice: type tool and any are not
# supported for this model" on sonnet-5-5 and opus-5-5 (measured 2026-10-01),
# so the node asks for output_config.format json_schema instead. The API
# rejects any object schema without "additionalProperties": false (measured
# 2026-10-01: 400 "For 'object' type, 'additionalProperties' must be
# explicitly set to false"), and ClaudeToolDefinition's default schema omits it.

PERSON_TOOL = [{
    "name": "extract_person",
    "description": "Extract a person",
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "born": {"type": "object", "properties": {"year": {"type": "integer"}}},
            "pets": {"type": "array", "items": {"type": "object", "properties": {"kind": {"type": "string"}}}},
        },
        "required": ["name"],
    },
}]

STRICT_PERSON_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "born": {"type": "object", "properties": {"year": {"type": "integer"}}, "additionalProperties": False},
        "pets": {"type": "array", "items": {"type": "object", "properties": {"kind": {"type": "string"}},
                                            "additionalProperties": False}},
    },
    "required": ["name"],
    "additionalProperties": False,
}


def _run_structured(client, tool=PERSON_TOOL, **widgets):
    from claude.structured_output import ClaudeStructuredOutput
    return asyncio.run(ClaudeStructuredOutput.execute(prompt="Ada, born 1815", tool=tool, client=client, **widgets)).args


def test_structured_output_requests_a_json_schema_not_a_forced_tool(monkeypatch):
    wire = Wire((200, message_body(text='{"name": "Ada"}')))
    _run_structured(_client(monkeypatch, wire), temperature=0.0, max_tokens=2048)
    body = wire.bodies[-1]
    assert body["max_tokens"] == 2048
    assert body["output_config"]["format"] == {"type": "json_schema", "schema": STRICT_PERSON_SCHEMA}
    assert "tool_choice" not in body
    assert "tools" not in body
    assert not SAMPLING & set(body)


def test_structured_output_tells_claude_what_the_json_is_for(monkeypatch):
    # The tool's name and description used to reach Claude via the tools list.
    wire = Wire((200, message_body(text="{}")))
    _run_structured(_client(monkeypatch, wire), system_prompt="Be terse.")
    assert wire.bodies[-1]["system"] == "Be terse.\n\nThe JSON you return is extract_person: Extract a person"


def test_structured_output_does_not_mutate_the_tool_definition(monkeypatch):
    import copy
    tool = copy.deepcopy(PERSON_TOOL)
    _run_structured(_client(monkeypatch, Wire((200, message_body(text="{}")))), tool=tool)
    assert tool == PERSON_TOOL


def test_structured_output_returns_the_json_and_the_thinking(monkeypatch):
    wire = Wire((200, message_body(text='{"name":"Ada","born":{"year":1815}}', thinking="She was born in 1815.")))
    json_output, thinking = _run_structured(_client(monkeypatch, wire))
    assert json_output == '{\n  "name": "Ada",\n  "born": {\n    "year": 1815\n  }\n}'
    assert thinking == "She was born in 1815."


def test_structured_output_rejects_an_explicit_additional_properties_true(monkeypatch):
    tool = [dict(PERSON_TOOL[0], input_schema={"type": "object", "properties": {}, "additionalProperties": True})]
    wire = Wire()
    with pytest.raises(ValueError, match="additionalProperties"):
        _run_structured(_client(monkeypatch, wire), tool=tool)
    assert wire.requests == []


def test_structured_output_truncated_by_max_tokens_says_so(monkeypatch):
    wire = Wire((200, message_body(text='{"name": "Ad', stop_reason="max_tokens")))
    with pytest.raises(ValueError, match="max_tokens"):
        _run_structured(_client(monkeypatch, wire))


# --- effort widget and max_tokens ceiling -------------------------------------
# Effort levels low..max are accepted by every offered model (measured
# 2026-10-01 on sonnet-5-5; build-with-claude/effort). "(model default)" omits
# the field so each model keeps its own default (high; medium on Opus 5.5 and Haiku 5.5).
# Every offered model allows 128K output tokens (GET /v1/models max_tokens).

WIDGET_TYPES = ("STRING", "INT", "FLOAT", "BOOLEAN", "COMBO")
EFFORT_OPTIONS = ["(model default)", "low", "medium", "high", "xhigh", "max"]

# Widget order before this change. widgets_values is positional, so these must
# stay in place and `effort` may only be appended after them.
PRIOR_WIDGETS = {
    "ClaudeTextGeneration": ["prompt", "system_prompt", "temperature", "max_tokens", "use_streaming", "seed", "model"],
    "ClaudeConversation": ["prompt", "system_prompt", "auto_trim", "reset_conversation", "temperature", "max_tokens", "seed", "model"],
    "ClaudePromptEnhancer": ["prompt", "style", "detail_level", "temperature", "max_tokens", "use_streaming", "seed", "model"],
    "ClaudeVisionAnalysis": ["question", "model", "detail_level", "max_tokens", "seed"],
    "ClaudeStructuredOutput": ["prompt", "system_prompt", "temperature", "max_tokens", "seed"],
}
DEFAULT_MAX_TOKENS = {
    "ClaudeTextGeneration": 8192,
    "ClaudeConversation": 8192,
    "ClaudePromptEnhancer": 8192,
    "ClaudeVisionAnalysis": 8192,
    "ClaudeStructuredOutput": 4096,
}


def _node_class(name):
    import importlib
    module = {
        "ClaudeTextGeneration": "text_generation",
        "ClaudeConversation": "conversation",
        "ClaudePromptEnhancer": "prompt_enhancer",
        "ClaudeVisionAnalysis": "vision_analysis",
        "ClaudeStructuredOutput": "structured_output",
    }[name]
    return getattr(importlib.import_module(f"claude.{module}"), name)


def _widgets(name):
    return [i for i in _node_class(name).define_schema().inputs if i.io_type in WIDGET_TYPES]


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_effort_is_appended_after_every_existing_widget(name):
    widgets = _widgets(name)
    prior = len(PRIOR_WIDGETS[name])
    assert [w.id for w in widgets[:prior + 1]] == PRIOR_WIDGETS[name] + ["effort"]
    effort = widgets[prior]
    assert list(effort.options) == EFFORT_OPTIONS
    assert effort.default == "(model default)"
    assert effort.optional is True


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_thinking_is_appended_after_effort(name):
    # No Claude node has a web/ extension adding a DOM widget, so the last
    # Python widget is also the last widgets_values slot.
    widgets = _widgets(name)
    assert [w.id for w in widgets] == PRIOR_WIDGETS[name] + ["effort", "thinking"]
    thinking = widgets[-1]
    assert list(thinking.options) == ["adaptive", "off"]
    assert thinking.default == "adaptive"
    assert thinking.optional is True


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_max_tokens_reaches_the_128k_output_limit_with_its_default(name):
    spec = next(w for w in _widgets(name) if w.id == "max_tokens")
    assert spec.max == 128_000
    assert spec.default == DEFAULT_MAX_TOKENS[name]


def _run(name, client, **widgets):
    if name == "ClaudeStructuredOutput":
        return _run_structured(client, **widgets)
    return TEXT_NODES[name](client, **widgets)


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_max_tokens_128000_reaches_claude(monkeypatch, name):
    # anthropic 2.4.0 refuses a non-streaming send above 21,333 tokens before
    # any HTTP; measured 2026-11-03, all five nodes raised at 128000.
    wire = Wire((200, message_body(text="{}")))
    _run(name, _client(monkeypatch, wire), max_tokens=128_000)
    assert wire.bodies[-1]["max_tokens"] == 128_000
    assert wire.bodies[-1]["stream"] is True


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_effort_choice_is_sent(monkeypatch, name):
    wire = Wire((200, message_body(text="{}")))
    _run(name, _client(monkeypatch, wire), effort="xhigh")
    assert wire.bodies[-1]["output_config"]["effort"] == "xhigh"


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_model_default_effort_sends_no_effort(monkeypatch, name):
    wire = Wire((200, message_body(text="{}")))
    _run(name, _client(monkeypatch, wire), effort="(model default)")
    assert "effort" not in wire.bodies[-1].get("output_config", {})


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_thinking_off_is_sent_as_the_models_off_setting(monkeypatch, name):
    # Sonnet 5 accepts {"type": "disabled"} (measured 2026-11-18).
    wire = Wire((200, message_body(text="{}")))
    _run(name, _client(monkeypatch, wire, model="claude-sonnet-5"), thinking="off")
    assert wire.bodies[-1]["thinking"] == {"type": "disabled"}


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_adaptive_thinking_widget_sends_adaptive_thinking(monkeypatch, name):
    wire = Wire((200, message_body(text="{}")))
    _run(name, _client(monkeypatch, wire), thinking="adaptive")
    assert wire.bodies[-1]["thinking"] == {"type": "adaptive", "display": "summarized"}


@pytest.mark.parametrize("name", PRIOR_WIDGETS)
def test_thinking_off_on_opus_5_5_fails_the_node_without_a_request(monkeypatch, name):
    # Opus 5.5 rejects every way of turning thinking off (measured 2026-11-18).
    wire = Wire((200, message_body(text="{}")))
    with pytest.raises(ValueError, match="claude-opus-5-5 cannot turn thinking off"):
        _run(name, _client(monkeypatch, wire, model="claude-opus-5-5"), thinking="off")
    assert wire.requests == []


def test_streaming_text_generation_sends_thinking_off(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_streaming=True, model="claude-haiku-5-5")
    assert _run_text_generation(client, use_streaming=True, thinking="off") == "ok"
    assert wire.bodies[-1]["stream"] is True
    assert wire.bodies[-1]["thinking"] == {"type": "disabled"}


def test_streaming_text_generation_sends_effort(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_streaming=True)
    assert _run_text_generation(client, use_streaming=True, effort="low") == "ok"
    assert wire.bodies[-1]["stream"] is True
    assert wire.bodies[-1]["output_config"] == {"effort": "low"}


# --- Streaming and per-node model overrides -----------------------------------


def test_prompt_enhancer_streams_with_the_chosen_model(monkeypatch):
    wire = Wire()
    client = _client(monkeypatch, wire, enable_streaming=True)
    assert _run_prompt_enhancer(client, use_streaming=True, model="claude-opus-5") == "ok"
    body = wire.bodies[-1]
    assert body["stream"] is True
    assert body["model"] == "claude-opus-5"


def test_conversation_trims_against_the_overridden_models_context(monkeypatch):
    # Client model with a small window, node override with 1M: trimming must
    # use the model that is actually called, so nothing is dropped here.
    from claude.claude_api.utils import TokenManager
    monkeypatch.setitem(TokenManager.CONTEXT_WINDOWS, "tiny-window-model", 3_000)
    # Trimming always keeps the 4 most recent messages, so the history needs more.
    turns = [{"role": role, "content": role[0] * 8_000} for role in ("user", "assistant") * 3]
    history = {"messages": turns, "system": None}
    wire = Wire()
    client = _client(monkeypatch, wire, model="tiny-window-model")
    _run_conversation(client, conversation_history=history, model="claude-opus-5", max_tokens=1024)
    body = wire.bodies[-1]
    assert body["model"] == "claude-opus-5"
    assert len(body["messages"]) == 7


def test_conversation_info_reports_usage_of_the_1m_window():
    # Every offered model has a 1M-token context window.
    from claude.conversation import ClaudeConversationInfo
    history = {"messages": [{"role": "user", "content": "x" * 400_000}], "system": None}
    info = ClaudeConversationInfo.execute(conversation_history=history).args[0]
    assert "~10.0% of 1,000,000-token window" in info


# --- ClaudeTokenCounter: Haiku 5.5 long-context tier ---------------------------
# about-claude/pricing "Long context pricing", read 2026-10-14: a Haiku 5.5
# prompt over 100,000 tokens is billed at $0.50/MTok input instead of $0.10.
# Without a client the counter estimates 4 characters per token.


def _token_summary(text, model="claude-haiku-5-5"):
    from claude.token_counter import ClaudeTokenCounter
    return asyncio.run(ClaudeTokenCounter.execute(text=text, model=model)).args[1]


def test_token_counter_prices_a_100k_token_haiku_prompt_at_the_base_rate():
    summary = _token_summary("a" * 400_000)
    assert "As Input:    $0.010000" in summary  # 100,000 x $0.10/M
    assert "Long context" not in summary


def test_token_counter_prices_a_100001_token_haiku_prompt_at_the_long_context_rate():
    summary = _token_summary("a" * 400_004)
    assert "As Input:    $0.050001" in summary  # 100,001 x $0.50/M = 0.0500005
    assert "Long context:" in summary


def test_token_counter_counts_with_its_model_widget_when_a_client_is_connected(monkeypatch):
    # The summary prices and sizes the count for the widget's model, so the
    # API must count with that model too, not the client's.
    from claude.token_counter import ClaudeTokenCounter
    wire = Wire()
    client = _client(monkeypatch, wire, model="claude-sonnet-5-5")
    count, summary = asyncio.run(
        ClaudeTokenCounter.execute(text="hello", model="claude-haiku-5-5", client=client)
    ).args
    request = wire.requests[-1]
    assert request.url.path == "/v1/messages/count_tokens"
    assert wire.bodies[-1]["model"] == "claude-haiku-5-5"
    assert count == 42
    assert "Model:            claude-haiku-5-5" in summary


def test_token_counter_fails_when_the_api_count_fails(monkeypatch):
    # With a client connected the node promises the API's count. When the API
    # refuses (measured 2026-11-18 on claude-fable-5-2), the node must fail
    # rather than pass a 4-chars-per-token guess, or 0, downstream.
    from claude.token_counter import ClaudeTokenCounter
    from tests.claude_wire import error_body
    wire = Wire(error_body(400, "invalid_request_error",
                           "In order to access this model, your organization or workspace must have data retention enabled."))
    client = _client(monkeypatch, wire)
    with pytest.raises(ValueError, match="Failed to count tokens: .*data retention enabled"):
        asyncio.run(ClaudeTokenCounter.execute(text="hello world, count me", model="claude-fable-5-2", client=client))


# --- A reply cut off at max_tokens is an error, never partial output ------------
# Measured 2026-10-14 on claude-haiku-5-5: PromptEnhancer at max_tokens=256
# came back with stop_reason "max_tokens" and a half-written prompt; with
# thinking on, a low max_tokens can also leave only a thinking block.

TRUNCATED = "cut off at max_tokens=256"


@pytest.mark.parametrize("node", TEXT_NODES)
def test_reply_cut_off_at_max_tokens_raises(monkeypatch, node):
    wire = Wire((200, message_body(text="A half-writ", stop_reason="max_tokens")))
    client = _client(monkeypatch, wire)
    with pytest.raises(ValueError, match=TRUNCATED):
        TEXT_NODES[node](client, max_tokens=256)
    # The truncated reply was billed, so its tokens still reach Usage Stats.
    assert client.get_usage_stats()["output_tokens"] == 5


def test_thinking_only_reply_at_max_tokens_names_max_tokens(monkeypatch):
    wire = Wire((200, message_body(text=None, stop_reason="max_tokens")))
    with pytest.raises(ValueError, match=TRUNCATED):
        _run_text_generation(_client(monkeypatch, wire), max_tokens=256)


@pytest.mark.parametrize("run", [_run_text_generation, _run_prompt_enhancer])
def test_streamed_reply_cut_off_at_max_tokens_raises(monkeypatch, run):
    wire = Wire((200, message_body(text="A half-writ", stop_reason="max_tokens")))
    client = _client(monkeypatch, wire, enable_streaming=True)
    with pytest.raises(ValueError, match=TRUNCATED):
        run(client, use_streaming=True, max_tokens=256)
    assert client.get_usage_stats()["output_tokens"] == 5


# --- ClaudeVisionAnalysis sends every image ------------------------------------
# build-with-claude/vision, measured 2026-11-03: a request takes up to 600
# images (601 returned 400 "too many images and documents: 601 + 0 > 600").
# Each side may be 8000 px (8001 returned 400), or 3000 px once a request has
# more than 20 images (21 at 3001 px returned 400 "...for many-image requests:
# 3000 pixels"; 21 at 3000 px returned 200).


def _sent_image_sizes(body):
    import base64
    import io
    from PIL import Image
    blocks = [block for block in body["messages"][0]["content"] if block["type"] == "image"]
    return [Image.open(io.BytesIO(base64.b64decode(block["source"]["data"]))).size for block in blocks]


def _run_vision_on(client, image, **widgets):
    from claude.vision_analysis import ClaudeVisionAnalysis
    return asyncio.run(ClaudeVisionAnalysis.execute(image=image, question="what?", client=client, **widgets)).args[0]


def test_vision_sends_every_image_in_the_primary_batch(monkeypatch):
    wire = Wire()
    _run_vision_on(_client(monkeypatch, wire), torch.zeros((4, 8, 8, 3)))
    assert len(_sent_image_sizes(wire.bodies[-1])) == 4


def test_vision_sends_every_additional_image_past_20(monkeypatch):
    wire = Wire()
    _run_vision_on(_client(monkeypatch, wire), torch.zeros((1, 8, 8, 3)), additional_images=torch.zeros((25, 8, 8, 3)))
    assert len(_sent_image_sizes(wire.bodies[-1])) == 26


def test_vision_sends_600_images(monkeypatch):
    wire = Wire()
    _run_vision_on(_client(monkeypatch, wire), torch.zeros((600, 2, 2, 3)))
    assert len(_sent_image_sizes(wire.bodies[-1])) == 600


def test_vision_refuses_601_images_before_sending(monkeypatch):
    wire = Wire()
    with pytest.raises(ValueError, match="Claude accepts at most 600 images per request; got 601$"):
        _run_vision_on(_client(monkeypatch, wire), torch.zeros((1, 2, 2, 3)), additional_images=torch.zeros((600, 2, 2, 3)))
    assert wire.requests == []


@pytest.mark.parametrize("primary, additional, width, sent_width", [
    (1, 19, 3001, 3001),  # 20 images: the 8000 px limit applies
    (1, 20, 3001, 3000),  # 21 images: every image, primary included, fits 3000 px
    (1, 0, 8001, 8000),
])
def test_vision_fits_each_image_to_the_side_limit_for_its_image_count(monkeypatch, primary, additional, width, sent_width):
    wire = Wire()
    extra = torch.zeros((additional, 8, width, 3)) if additional else None
    _run_vision_on(_client(monkeypatch, wire), torch.zeros((primary, 8, width, 3)), additional_images=extra)
    sizes = _sent_image_sizes(wire.bodies[-1])
    assert len(sizes) == primary + additional
    assert {max(size) for size in sizes} == {sent_width}


def test_vision_refuses_an_image_over_10mb_of_base64_before_sending(monkeypatch):
    import numpy as np
    noise = np.random.default_rng(0).integers(0, 256, (1700, 1700, 3), dtype=np.uint8)
    image = torch.from_numpy(noise.astype(np.float32) / 255.0).unsqueeze(0)
    wire = Wire()
    with pytest.raises(ValueError, match=r"Image 2 of 2: Image is \d+ bytes as base64; Claude accepts at most 10485760$"):
        _run_vision_on(_client(monkeypatch, wire), torch.zeros((1, 8, 8, 3)), additional_images=image)
    assert wire.requests == []


# --- ClaudeAPIClient: speed and cache_ttl ----------------------------------------
# No web/ extension adds a DOM widget to ClaudeAPIClient (erpk_settings.js only
# disables api_key), so appending after enable_caching keeps every saved
# workflow's widgets_values in place.

API_CLIENT_PRIOR_WIDGETS = ["model", "api_key", "enable_streaming", "enable_caching"]


def test_api_client_appends_speed_then_cache_ttl_after_enable_caching():
    from claude.nodes import ClaudeAPIClient
    inputs = ClaudeAPIClient.define_schema().inputs
    assert [i.id for i in inputs] == API_CLIENT_PRIOR_WIDGETS + ["speed", "cache_ttl"]
    speed, cache_ttl = inputs[-2:]
    assert (list(speed.options), speed.default, speed.optional) == (["standard", "fast"], "standard", True)
    assert (list(cache_ttl.options), cache_ttl.default, cache_ttl.optional) == (["5m", "1h"], "5m", True)


def _api_client(monkeypatch, wire, **widgets):
    wire.install(monkeypatch)
    from claude.nodes import ClaudeAPIClient
    return ClaudeAPIClient.execute(api_key="test-key", **widgets).args[0]


def test_api_client_fast_and_1h_reach_the_request(monkeypatch):
    wire = Wire((200, message_body(model="claude-opus-5-5")))
    client = _api_client(monkeypatch, wire, model="claude-opus-5-5", speed="fast", cache_ttl="1h")
    assert _run_text_generation(client) == "ok"
    body = wire.bodies[-1]
    assert body["speed"] == "fast"
    assert body["cache_control"] == {"type": "ephemeral", "ttl": "1h"}


def test_api_client_defaults_send_no_speed_and_a_5m_cache(monkeypatch):
    # A workflow saved before speed and cache_ttl existed restores neither.
    wire = Wire()
    client = _api_client(monkeypatch, wire, model="claude-sonnet-5-5")
    assert _run_text_generation(client) == "ok"
    body = wire.bodies[-1]
    assert "speed" not in body
    assert body["cache_control"] == {"type": "ephemeral"}


def test_fast_client_with_a_node_override_to_a_model_without_fast_fails_without_a_request(monkeypatch):
    wire = Wire()
    client = _api_client(monkeypatch, wire, model="claude-opus-5-5", speed="fast")
    with pytest.raises(ValueError) as raised:
        _run_text_generation(client, model="claude-haiku-5-5")
    assert str(raised.value) == (
        "Failed to generate text: speed 'fast' is not available on claude-haiku-5-5. Models that accept it: "
        "claude-opus-5-5, claude-fable-5-2. Set speed to standard or pick one of those models"
    )
    assert wire.requests == []
