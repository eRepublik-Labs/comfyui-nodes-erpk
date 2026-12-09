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
