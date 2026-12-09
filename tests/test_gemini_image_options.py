# ABOUTME: Tests the request the Gemini image nodes send per model: timeout, size, background and thinking,
# ABOUTME: what they refuse before a paid call, and the IMAGE and MASK outputs decoded from the reply.

import asyncio
import io
from types import SimpleNamespace

import pytest
from google import genai
from google.genai import types as genai_types

from erpk.gemini.gemini_api.client import GeminiClient
from erpk.gemini.nodes import GeminiImageEdit, GeminiImageGeneration

NB3 = "gemini-nano-banana-3"
NB21 = "gemini-nano-banana-2.1"


def _png_bytes(mode="RGB", size=(8, 8), color=(255, 0, 0)):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, "PNG")
    return buffer.getvalue()


def _image_reply(data):
    return genai_types.GenerateContentResponse(candidates=[genai_types.Candidate(
        content=genai_types.Content(role="model", parts=[genai_types.Part(
            inline_data=genai_types.Blob(data=data, mime_type="image/png"))]),
        finish_reason=genai_types.FinishReason.STOP,
    )])


class _RecordingModels:
    """Stands in for genai.Client.models: records each request and answers with `reply`,
    or raises it when it is an exception."""

    def __init__(self, reply):
        self.reply = reply
        self.requests = []

    def generate_content(self, model, contents, config):
        self.requests.append(SimpleNamespace(model=model, contents=contents, config=config))
        if isinstance(self.reply, BaseException):
            raise self.reply
        return self.reply


@pytest.fixture
def reply():
    return {"value": _image_reply(_png_bytes())}


@pytest.fixture
def models(monkeypatch, reply):
    pytest.importorskip("torch")
    recorder = _RecordingModels(None)
    monkeypatch.setattr(genai, "Client", lambda **kwargs: SimpleNamespace(models=recorder))

    def set_reply(value):
        recorder.reply = value
    recorder.set_reply = set_reply
    recorder.set_reply(reply["value"])
    return recorder


def _tensor(width, height):
    import torch

    return torch.zeros(1, height, width, 3)


def _generate(**inputs):
    return asyncio.run(GeminiImageGeneration.execute(
        prompt="a red square", client=GeminiClient(api_key="test-key"), **inputs))


def _edit(**inputs):
    return asyncio.run(GeminiImageEdit.execute(
        prompt="add a hat", client=GeminiClient(api_key="test-key"), image=_tensor(4, 4), **inputs))


NODES = [pytest.param(_generate, id="generate"), pytest.param(_edit, id="edit")]


# --- Timeout -----------------------------------------------------------------
# Nano Banana 3 docs: set the timeout to 300 s or more for 4K/8K at high
# thinking. A timed-out image call may already be generated and billed.


@pytest.mark.parametrize("run", NODES)
@pytest.mark.parametrize("model, timeout_ms", [(NB3, 900000), (NB21, 300000)])
def test_the_request_carries_the_model_timeout(models, run, model, timeout_ms):
    run(model=model)
    (request,) = models.requests
    assert request.model == model
    assert request.config.http_options.timeout == timeout_ms


@pytest.mark.parametrize("run", NODES)
def test_a_timed_out_image_call_is_sent_once(models, run):
    models.set_reply(TimeoutError("read timed out"))
    with pytest.raises(ValueError, match="read timed out$"):
        run(model=NB3)
    assert len(models.requests) == 1


# --- Widgets -----------------------------------------------------------------

WIDGET_TYPES = ("STRING", "INT", "FLOAT", "BOOLEAN", "COMBO")


def _frontend_widget_order(node_cls):
    # Required widgets first, then optional, each in schema order
    # (getOrderedInputSpecs in the ComfyUI frontend); widgets_values follows it.
    widgets = [i for i in node_cls.define_schema().inputs if i.io_type in WIDGET_TYPES]
    return [i.id for i in widgets if not i.optional] + [i.id for i in widgets if i.optional]


def test_generate_appends_background_and_thinking_after_every_saved_widget():
    assert _frontend_widget_order(GeminiImageGeneration) == [
        "prompt", "seed", "model", "temperature", "aspect_ratio", "image_size",
        "response_modalities", "enable_google_search", "background", "thinking",
    ]


@pytest.mark.parametrize("node_cls", [GeminiImageGeneration, GeminiImageEdit])
def test_background_and_thinking_options(node_cls):
    inputs = {i.id: i for i in node_cls.define_schema().inputs}
    assert list(inputs["background"].options) == ["default", "transparent"]
    assert list(inputs["thinking"].options) == ["default", "minimal", "medium", "high"]
    for name in ("background", "thinking"):
        assert inputs[name].default == "default"
        assert inputs[name].optional is True


# --- Refused before the paid call ---------------------------------------------
# Transparent: 400 "Transparent image generation is not supported by this
# model." on Nano Banana 2.1, 3.1 Flash, 3.1 Flash Lite and 3 Pro (i015, i017,
# i019, i021). Thinking: Nano Banana 3 took minimal, medium and high (i010-i012);
# Nano Banana 2.1, 3.1 Flash and 3.1 Flash Lite took high (2026-11-18 probe);
# nothing else was measured.


@pytest.mark.parametrize("run", NODES)
@pytest.mark.parametrize("model", [NB21, "gemini-3.1-flash-image", "gemini-3.1-flash-lite-image",
                                   "gemini-3-pro-image"])
def test_transparent_background_off_nano_banana_3_is_refused(models, run, model):
    with pytest.raises(ValueError) as exc:
        run(model=model, background="transparent")
    assert str(exc.value) == (
        f"background 'transparent' is not supported by {model}; "
        "models that accept it: gemini-nano-banana-3")
    assert models.requests == []


@pytest.mark.parametrize("run", NODES)
@pytest.mark.parametrize("level", ["minimal", "medium"])
@pytest.mark.parametrize("model", [NB21, "gemini-3.1-flash-image", "gemini-3.1-flash-lite-image",
                                   "gemini-3-pro-image"])
def test_minimal_and_medium_thinking_are_nano_banana_3_only(models, run, level, model):
    with pytest.raises(ValueError) as exc:
        run(model=model, thinking=level)
    assert str(exc.value) == (
        f"thinking '{level}' is not supported by {model}; models that accept it: gemini-nano-banana-3")
    assert models.requests == []


@pytest.mark.parametrize("run", NODES)
def test_high_thinking_is_refused_on_3_pro_image(models, run):
    with pytest.raises(ValueError) as exc:
        run(model="gemini-3-pro-image", thinking="high")
    assert str(exc.value) == (
        "thinking 'high' is not supported by gemini-3-pro-image; models that accept it: "
        "gemini-nano-banana-3, gemini-nano-banana-2.1, gemini-3.1-flash-image, gemini-3.1-flash-lite-image")
    assert models.requests == []


def test_edit_refuses_before_reading_the_grid(models):
    # No image socket and a grid entry that does not exist: reading the grid would raise.
    with pytest.raises(ValueError) as exc:
        asyncio.run(GeminiImageEdit.execute(
            prompt="add a hat", client=GeminiClient(api_key="test-key"), model=NB21,
            background="transparent", grid_images='["gone.png"]'))
    assert str(exc.value) == (
        "background 'transparent' is not supported by gemini-nano-banana-2.1; "
        "models that accept it: gemini-nano-banana-3")


def test_every_image_model_has_a_thinking_entry():
    from erpk.gemini.nodes import IMAGE_MODELS, _IMAGE_THINKING
    assert set(_IMAGE_THINKING) == set(IMAGE_MODELS)


# --- Sent -----------------------------------------------------------------------


@pytest.mark.parametrize("run", NODES)
@pytest.mark.parametrize("model, level", [
    (NB3, "minimal"), (NB3, "medium"), (NB3, "high"),
    (NB21, "high"), ("gemini-3.1-flash-image", "high"), ("gemini-3.1-flash-lite-image", "high"),
])
def test_an_accepted_thinking_level_is_sent(models, run, model, level):
    run(model=model, thinking=level)
    (request,) = models.requests
    assert request.config.thinking_config.thinking_level == level.upper()


@pytest.mark.parametrize("run", NODES)
def test_default_thinking_sends_no_thinking_config(models, run):
    run(model=NB3)
    (request,) = models.requests
    assert request.config.thinking_config is None


@pytest.fixture
def wire(monkeypatch):
    """A real genai.Client whose HTTP goes to an in-process transport: records each request body."""
    import base64
    import json

    import httpx

    pytest.importorskip("torch")
    sent = []

    def handler(request):
        sent.append(SimpleNamespace(path=request.url.path, body=json.loads(request.content)))
        return httpx.Response(200, json={"candidates": [{
            "content": {"role": "model", "parts": [{"inlineData": {
                "mimeType": "image/png", "data": base64.b64encode(_png_bytes()).decode()}}]},
            "finishReason": "STOP",
        }]})

    real_client = genai.Client

    def client(api_key, http_options):
        return real_client(api_key=api_key, http_options=genai_types.HttpOptions(
            timeout=http_options.timeout, httpx_client=httpx.Client(transport=httpx.MockTransport(handler))))

    monkeypatch.setattr(genai, "Client", client)
    return sent


@pytest.mark.parametrize("run", NODES)
def test_transparent_joins_the_image_config_on_the_wire(wire, run):
    run(model=NB3, background="transparent", image_size="2K", aspect_ratio="1:1")
    (request,) = wire
    assert request.path == "/v1beta/models/gemini-nano-banana-3:generateContent"
    assert request.body["generationConfig"]["imageConfig"] == {
        "aspectRatio": "1:1", "imageSize": "2K", "background": "TRANSPARENT"}


@pytest.mark.parametrize("run", NODES)
def test_transparent_alone_is_the_whole_image_config(wire, run):
    run(model=NB3, background="transparent")
    (request,) = wire
    assert request.body["generationConfig"]["imageConfig"] == {"background": "TRANSPARENT"}


@pytest.mark.parametrize("run", NODES)
def test_default_background_sends_no_image_config(wire, run):
    run(model=NB3)
    (request,) = wire
    assert "imageConfig" not in request.body["generationConfig"]


@pytest.mark.parametrize("run", NODES)
def test_thinking_reaches_the_wire(wire, run):
    run(model=NB3, thinking="minimal")
    (request,) = wire
    # google-genai 2.30.1 writes this field by its proto name; the API takes
    # either spelling, as the text nodes' thinking_level shows.
    assert request.body["generationConfig"]["thinkingConfig"] == {"thinking_level": "MINIMAL"}


# --- IMAGE and MASK outputs -----------------------------------------------------
# The mask is 1 - alpha, as ComfyUI's LoadImage builds it. Nano Banana 3 answers
# background="transparent" with an RGBA PNG (i013) and otherwise with an opaque JPEG (i001).


@pytest.mark.parametrize("node_cls", [GeminiImageGeneration, GeminiImageEdit])
def test_mask_is_the_last_output(node_cls):
    outputs = node_cls.define_schema().outputs
    assert [(o.id, o.io_type) for o in outputs] == [
        ("image", "IMAGE"), ("description", "STRING"), ("mask", "MASK")]


def _rgba_png():
    from PIL import Image

    img = Image.new("RGBA", (3, 1))
    img.putdata([(10, 20, 30, 0), (40, 50, 60, 255), (70, 80, 90, 51)])
    buffer = io.BytesIO()
    img.save(buffer, "PNG")
    return buffer.getvalue()


@pytest.mark.parametrize("run", NODES)
def test_alpha_becomes_the_mask_and_the_image_keeps_its_colors(models, run):
    models.set_reply(_image_reply(_rgba_png()))
    image, description, mask = run(model=NB3, background="transparent").result
    assert description == ""
    assert tuple(image.shape) == (1, 1, 3, 3)
    assert (image[0, 0] * 255).round().tolist() == [[10, 20, 30], [40, 50, 60], [70, 80, 90]]
    assert tuple(mask.shape) == (1, 1, 3)
    assert mask[0, 0].tolist() == pytest.approx([1.0, 0.0, 0.8])


@pytest.mark.parametrize("run", NODES)
def test_an_opaque_image_gives_an_all_zero_mask_of_its_size(models, run):
    models.set_reply(_image_reply(_png_bytes(size=(5, 3))))
    image, _, mask = run(model=NB3).result
    assert tuple(image.shape) == (1, 3, 5, 3)
    assert tuple(mask.shape) == (1, 3, 5)
    assert mask.abs().sum().item() == 0.0


@pytest.mark.parametrize("run", NODES)
def test_a_palette_png_with_a_transparent_index_masks_that_index(models, run):
    from PIL import Image

    img = Image.new("P", (2, 1))
    img.putpalette([0, 0, 0, 255, 255, 255])
    img.putdata([0, 1])
    buffer = io.BytesIO()
    img.save(buffer, "PNG", transparency=0)
    models.set_reply(_image_reply(buffer.getvalue()))
    _, _, mask = run(model=NB3).result
    assert mask[0, 0].tolist() == [1.0, 0.0]
