# ABOUTME: Tests for OpenAI model list completeness and configuration sets
# ABOUTME: Verifies reasoning models, token param models, and vision models are consistent

import asyncio
from types import SimpleNamespace

import pytest

from erpk.openai.openai_api.client import OpenAIClient


class TestOpenAIModels:
    """Test OpenAI model list and configuration."""

    def test_all_reasoning_models_in_new_token_param(self):
        """Every reasoning model should also use max_completion_tokens."""
        from erpk.openai.openai_api.client import OpenAIClient
        for model in OpenAIClient.REASONING_MODELS:
            assert model in OpenAIClient.NEW_TOKEN_PARAM_MODELS, (
                f"{model} is in REASONING_MODELS but not NEW_TOKEN_PARAM_MODELS"
            )

    def test_all_reasoning_models_in_models_dict(self):
        """Every reasoning model should appear in the main MODELS dict."""
        from erpk.openai.openai_api.client import OpenAIClient
        for model in OpenAIClient.REASONING_MODELS:
            assert model in OpenAIClient.MODELS, (
                f"{model} is in REASONING_MODELS but not MODELS"
            )

    def test_default_model_is_gpt_6_2_sol(self):
        """Alex's call (2026-11-18): gpt-6.2-sol is the default text model."""
        from erpk.openai.openai_api.client import OpenAIClient
        assert OpenAIClient.DEFAULT_MODEL == "gpt-6.2-sol"

    def test_every_text_node_defaults_to_gpt_6_2_sol(self):
        from erpk.openai.nodes import OpenAITextGeneration, OpenAIChat, OpenAIVision
        for node in (OpenAITextGeneration, OpenAIChat, OpenAIVision):
            model = next(i for i in node.define_schema().inputs if i.id == "model")
            assert model.default == "gpt-6.2-sol", node.__name__
            assert model.default in model.options, node.__name__

    @pytest.mark.parametrize("m", ["gpt-6.2-sol", "gpt-6.2-astra"])
    def test_gpt_6_2_tiers_offered_as_reasoning_models(self, m):
        """gpt-6.2-sol and gpt-6.2-astra, measured on chat.completions
        2026-11-18: effort low/medium/high/xhigh 200, none/minimal/max 400;
        temperature 0.7, top_p 0.5 and stop 400; verbosity low/medium/high
        200; legacy max_tokens 400. On Responses, effort low to max 200 and
        none/minimal 400."""
        from erpk.openai.image_nodes import RESPONSES_MAINLINE_MODELS
        from erpk.openai.nodes import TEXT_MODELS, VISION_MODELS
        assert m in TEXT_MODELS and m in VISION_MODELS and m in RESPONSES_MAINLINE_MODELS
        assert m in OpenAIClient.REASONING_MODELS
        assert m in OpenAIClient.NEW_TOKEN_PARAM_MODELS
        assert m in OpenAIClient.NO_SAMPLING_MODELS
        assert m in OpenAIClient.VERBOSITY_MODELS
        assert m not in OpenAIClient.EFFORT_NONE_MODELS
        for effort in ("low", "medium", "high", "xhigh", "max"):
            assert OpenAIClient._effort_for(m, effort) == effort
        assert OpenAIClient._effort_for(m, "minimal") == "low"
        assert OpenAIClient._effort_for(m, "none") is None

    @pytest.mark.parametrize("m", ["gpt-6.2-sol", "gpt-6.2-astra"])
    def test_gpt_6_2_request_drops_what_the_model_rejects(self, m):
        """effort none, temperature 0.7, top_p and stop all 400 on 6.2
        (measured 2026-11-18), so none of them may reach the request."""
        client = OpenAIClient.__new__(OpenAIClient)
        client.system_instruction = None
        client.model_name = m
        sent = {}

        def record(**params):
            sent.update(params)
            message = SimpleNamespace(content="ok")
            usage = SimpleNamespace(prompt_tokens=1, completion_tokens=1)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=message, finish_reason="stop")], usage=usage, service_tier="default",
            )

        client.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=record)))
        asyncio.run(client.generate_content(
            "hi", model=m, max_tokens=256, temperature=0.7, top_p=0.5, stop_sequences=["zzz"],
            reasoning_effort="none", verbosity="low",
        ))
        assert sent == {
            "model": m, "messages": [{"role": "user", "content": "hi"}],
            "max_completion_tokens": 256, "verbosity": "low",
        }

    def test_gpt_6_1_sol_offered_as_reasoning_model(self):
        """gpt-6.1-sol, measured on chat.completions 2026-10-01: effort
        low/medium/high/xhigh 200, none/minimal/max 400; verbosity 200;
        legacy max_tokens 400 (needs max_completion_tokens)."""
        from erpk.openai.openai_api.client import OpenAIClient
        m = "gpt-6.1-sol"
        assert m in OpenAIClient.MODELS
        assert m in OpenAIClient.REASONING_MODELS
        assert m in OpenAIClient.NEW_TOKEN_PARAM_MODELS
        assert m in OpenAIClient.VERBOSITY_MODELS
        assert OpenAIClient._effort_for(m, "minimal") == "low"
        # 'none' 400s here, so it is omitted (Alex's 2026-10-14 ruling).
        assert OpenAIClient._effort_for(m, "none") is None
        assert OpenAIClient._effort_for(m, "xhigh") == "xhigh"

    def test_gpt_6_1_terra_offered_as_reasoning_model(self):
        """gpt-6.1-terra, measured on chat.completions 2026-11-03: effort
        none/low/medium/high/xhigh 200, minimal and max 400; temperature 0.5
        400 unless effort is none, where temperature and top_p return 200;
        verbosity low/medium/high 200; max_tokens 400 (needs
        max_completion_tokens); response.model echoed "gpt-6.1-terra". On
        Responses with the image tool, effort none to max 200, minimal 400."""
        from erpk.openai.image_nodes import RESPONSES_MAINLINE_MODELS
        m = "gpt-6.1-terra"
        assert m in OpenAIClient.MODELS
        assert m in OpenAIClient.REASONING_MODELS
        assert m in OpenAIClient.NEW_TOKEN_PARAM_MODELS
        assert m in OpenAIClient.NO_SAMPLING_MODELS
        assert m in OpenAIClient.VERBOSITY_MODELS
        assert m in OpenAIClient.EFFORT_NONE_MODELS
        assert OpenAIClient.UNSUPPORTED_EFFORT[m] == {"minimal"}
        assert m in RESPONSES_MAINLINE_MODELS
        assert RESPONSES_MAINLINE_MODELS[0] == "gpt-6.2-sol"
        for effort in ("none", "low", "medium", "high", "xhigh"):
            assert OpenAIClient._effort_for(m, effort) == effort
        assert OpenAIClient._effort_for(m, "minimal") == "low"
        # max 400s on chat.completions, where the text nodes stop at xhigh,
        # but returns 200 on Responses, which shares _effort_for.
        assert OpenAIClient._effort_for(m, "max") == "max"

    def test_gpt_56_tiers_present(self):
        """GPT-5.6 Sol/Terra/Luna are selectable in MODELS."""
        from erpk.openai.openai_api.client import OpenAIClient
        for m in ("gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna"):
            assert m in OpenAIClient.MODELS, f"{m} missing from MODELS"

    def test_gpt_56_sol_in_config_sets(self):
        """GPT-5.6 Sol is a gpt-5.x flagship: reasoning + new token param + verbosity."""
        from erpk.openai.openai_api.client import OpenAIClient
        assert "gpt-5.6-sol" in OpenAIClient.REASONING_MODELS
        assert "gpt-5.6-sol" in OpenAIClient.NEW_TOKEN_PARAM_MODELS
        assert "gpt-5.6-sol" in OpenAIClient.VERBOSITY_MODELS

    def test_gpt_6_astra_offered_as_reasoning_model(self):
        """gpt-6-astra: Chat Completions supported, reasoning.effort
        low/medium/high/xhigh, max_completion_tokens family. verbosity=low
        returned 200 on chat.completions (measured 2026-09-23), so the
        node's verbosity choice must reach it rather than being dropped."""
        from erpk.openai.openai_api.client import OpenAIClient
        assert "gpt-6-astra" in OpenAIClient.MODELS
        assert "gpt-6-astra" in OpenAIClient.REASONING_MODELS
        assert "gpt-6-astra" in OpenAIClient.NEW_TOKEN_PARAM_MODELS
        assert "gpt-6-astra" in OpenAIClient.VERBOSITY_MODELS

    def test_gpt_6_sol_and_luna_offered_as_reasoning_models(self):
        """gpt-6-sol / gpt-6-luna, measured on chat.completions 2026-09-23:
        reasoning_effort none/low/medium/high/xhigh accepted, verbosity=low
        accepted, temperature=0.7 rejected (reasoning models omit it)."""
        from erpk.openai.openai_api.client import OpenAIClient
        for m in ("gpt-6-sol", "gpt-6-luna"):
            assert m in OpenAIClient.MODELS, m
            assert m in OpenAIClient.REASONING_MODELS, m
            assert m in OpenAIClient.NEW_TOKEN_PARAM_MODELS, m
            assert m in OpenAIClient.VERBOSITY_MODELS, m


class TestGptImage25:
    """gpt-image-2.5-sunburst / -flare: images/generations + edits only, same
    size envelope as gpt-image-2, quality adds xhigh and max."""

    MODELS_25 = ("gpt-image-2.5-sunburst", "gpt-image-2.5-flare")

    def test_offered_with_the_gpt_image_2_envelope(self):
        for m in self.MODELS_25:
            caps = OpenAIClient.IMAGE_MODELS[m]
            assert (caps.custom_size, caps.input_fidelity, caps.transparent_background) == (True, False, True)

    def test_offered_inside_responses_image_tool(self):
        # The model pages list v1/responses as "Not supported" as a top-level
        # model, but also say: "Select it directly in the Image API or as the
        # model of the Responses API image generation tool." The tool accepted
        # both IDs on 2026-10-01 while rejecting a bogus one.
        from erpk.openai.image_nodes import RESPONSES_IMAGE_MODELS
        for m in self.MODELS_25:
            assert m in RESPONSES_IMAGE_MODELS

    def test_xhigh_and_max_quality_only_reach_25_models(self):
        # "Earlier GPT Image models support quality settings up to high."
        for m in self.MODELS_25:
            assert OpenAIClient._quality_for(m, "max") == "max"
            assert OpenAIClient._quality_for(m, "xhigh") == "xhigh"
        assert OpenAIClient._quality_for("gpt-image-2", "max") == "high"
        assert OpenAIClient._quality_for("gpt-image-2", "xhigh") == "high"
        assert OpenAIClient._quality_for("gpt-image-2", "low") == "low"


class TestGptImage26:
    """gpt-image-2.6-sunburst / -flare, measured 2026-11-05 on images.generate,
    images.edit and the Responses image tool: all 200; xhigh 200, transparent
    200, 1040x1040 200, input_fidelity 400."""

    MODELS_26 = ("gpt-image-2.6-sunburst", "gpt-image-2.6-flare")

    def test_capabilities(self):
        for m in self.MODELS_26:
            caps = OpenAIClient.IMAGE_MODELS[m]
            assert (caps.max_quality, caps.transparent_background, caps.custom_size,
                    caps.input_fidelity, caps.complexity) == ("max", True, True, False, True)

    def test_offered_on_every_image_node(self):
        from erpk.openai.image_nodes import IMAGE_MODELS, EDIT_MODELS, RESPONSES_IMAGE_MODELS
        for m in self.MODELS_26:
            assert m in IMAGE_MODELS and m in EDIT_MODELS and m in RESPONSES_IMAGE_MODELS

    def test_xhigh_and_max_pass_through(self):
        for m in self.MODELS_26:
            assert OpenAIClient._quality_for(m, "xhigh") == "xhigh"
            assert OpenAIClient._quality_for(m, "max") == "max"

    def test_complexity_reaches_only_26(self, capsys):
        assert OpenAIClient._complexity_for("gpt-image-2.6-flare", "low") == "low"
        assert OpenAIClient._complexity_for("gpt-image-2.6-sunburst", "high") == "high"
        assert OpenAIClient._complexity_for("gpt-image-2.6-flare", "auto") is None
        assert capsys.readouterr().out == ""
        assert OpenAIClient._complexity_for("gpt-image-2.5-flare", "low") is None
        assert OpenAIClient._complexity_for("gpt-image-2", "medium") is None
        assert capsys.readouterr().out == (
            "[OpenAI] gpt-image-2.5-flare does not support complexity; omitting 'low'\n"
            "[OpenAI] gpt-image-2 does not support complexity; omitting 'medium'\n"
        )


class TestReasoningEffortClamp:
    """gpt-5.6 Sol/Terra/Luna document none/low/medium/high/xhigh/max and
    gpt-6-astra documents low/medium/high/xhigh/max; neither lists minimal.
    The node offers minimal and none: 'minimal' clamps to low, and 'none' is
    omitted where it 400s (gpt-6.1-sol and gpt-6-astra, measured 2026-10-14)
    rather than earning a 400."""

    def test_minimal_clamps_to_low_on_56_and_6(self):
        for m in ("gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
                  "gpt-6-astra", "gpt-6-sol", "gpt-6-luna"):
            assert OpenAIClient._effort_for(m, "minimal") == "low", m

    def test_none_omitted_only_where_rejected(self):
        assert OpenAIClient._effort_for("gpt-6-astra", "none") is None
        assert OpenAIClient._effort_for("gpt-5.6-sol", "none") == "none"
        assert OpenAIClient._effort_for("gpt-6-sol", "none") == "none"
        assert OpenAIClient._effort_for("gpt-6-luna", "none") == "none"

    def test_documented_values_pass_through(self):
        assert OpenAIClient._effort_for("gpt-6-astra", "xhigh") == "xhigh"
        assert OpenAIClient._effort_for("gpt-5.6-sol", "low") == "low"



class TestOfferedCatalog:
    """Alex's 2026-10-01 cut: retired and Responses-only text models leave the
    dropdowns (the three -pro models 404 on chat.completions), and the GPT
    Image 1.x models leave the image nodes."""

    KEPT_TEXT = {
        "gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
        "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna", "chat-latest",
    }
    KEPT_IMAGE = {
        "gpt-image-2.6-sunburst", "gpt-image-2.6-flare",
        "gpt-image-2.5-sunburst", "gpt-image-2.5-flare", "gpt-image-2",
    }

    def test_text_dropdowns_offer_exactly_the_kept_models(self):
        from erpk.openai.nodes import TEXT_MODELS, VISION_MODELS
        assert set(TEXT_MODELS) == self.KEPT_TEXT
        assert set(VISION_MODELS) == self.KEPT_TEXT

    def test_per_model_sets_name_only_offered_models(self):
        for name in ("NEW_TOKEN_PARAM_MODELS", "REASONING_MODELS", "VERBOSITY_MODELS"):
            stray = set(getattr(OpenAIClient, name)) - self.KEPT_TEXT
            assert not stray, f"{name} still names {stray}"
        assert set(OpenAIClient.UNSUPPORTED_EFFORT) <= self.KEPT_TEXT

    def test_image_nodes_offer_exactly_the_kept_models(self):
        from erpk.openai.image_nodes import IMAGE_MODELS, EDIT_MODELS
        assert set(IMAGE_MODELS) == self.KEPT_IMAGE
        assert set(EDIT_MODELS) == self.KEPT_IMAGE
        assert set(OpenAIClient.IMAGE_MODELS) == self.KEPT_IMAGE

    def test_generation_quality_drops_dalle_only_values(self):
        # The images reference marks hd and standard "only supported by
        # retired DALL-E models"; no kept model accepts them.
        from erpk.openai.image_nodes import OpenAIImageGeneration
        quality = next(i for i in OpenAIImageGeneration.define_schema().inputs if i.id == "quality")
        assert quality.options == ["auto", "low", "medium", "high", "xhigh", "max"]

    def test_every_responses_size_fits_the_gpt_image_2_envelope(self):
        # All kept image models share gpt-image-2's envelope, so a size the
        # preflight rejects (256x256, 512x512) can never succeed.
        from erpk.openai.image_nodes import GEN_SIZES
        client = OpenAIClient.__new__(OpenAIClient)
        for size in GEN_SIZES:
            client._validate_size_for_gpt_image_2(size)


class TestMaxTokensCap:
    """gpt-6.1-sol's model page gives 128,000 max output tokens; the node cap
    was 16384, which hid most of that. The default stays at 4096."""

    def test_text_nodes_allow_the_vendor_max_output(self):
        from erpk.openai.nodes import OpenAITextGeneration, OpenAIChat, OpenAIVision
        for node in (OpenAITextGeneration, OpenAIChat, OpenAIVision):
            inp = next(i for i in node.define_schema().inputs if i.id == "max_tokens")
            assert inp.max == 128000, node.__name__
            assert inp.default == 4096, node.__name__


class TestImageModelDefaults:
    """Alex's 2026-11-05 call: Image Generation and the Responses image tool
    default to gpt-image-2.6-flare, Image Edit to gpt-image-2.6-sunburst. The
    Responses tool took gpt-image-2.6-flare with a 200 (measured 2026-11-05).
    A saved workflow keeps the model it stored; only a new node, or a prompt
    that omits the input, gets these."""

    @pytest.mark.parametrize("node_name,input_id,expected", [
        ("OpenAIImageGeneration", "model", "gpt-image-2.6-flare"),
        ("OpenAIImageResponses", "image_model", "gpt-image-2.6-flare"),
        ("OpenAIImageEdit", "model", "gpt-image-2.6-sunburst"),
    ])
    def test_new_node_starts_on_the_documented_model(self, node_name, input_id, expected):
        import erpk.openai.image_nodes as image_nodes
        inputs = getattr(image_nodes, node_name).define_schema().inputs
        model = next(i for i in inputs if i.id == input_id)
        assert model.default == expected
        assert expected in model.options

    @staticmethod
    def _recording_client(method_name, seen):
        async def record(**kwargs):
            seen.update(kwargs)
            return {"blocked": True, "error": "stop here"}
        return SimpleNamespace(**{method_name: record})

    def test_generation_without_a_model_sends_26_flare(self):
        from erpk.openai.image_nodes import OpenAIImageGeneration
        seen = {}
        with pytest.raises(ValueError, match="stop here"):
            asyncio.run(OpenAIImageGeneration.execute(
                "a cat", client=self._recording_client("generate_image", seen),
            ))
        assert seen["model"] == "gpt-image-2.6-flare"

    def test_responses_without_an_image_model_sends_26_flare(self):
        from erpk.openai.image_nodes import OpenAIImageResponses
        seen = {}
        with pytest.raises(ValueError, match="stop here"):
            asyncio.run(OpenAIImageResponses.execute(
                "a cat", client=self._recording_client("generate_image_via_responses", seen),
            ))
        assert seen["image_model"] == "gpt-image-2.6-flare"

    def test_edit_without_a_model_sends_26_sunburst(self):
        torch = pytest.importorskip("torch")
        from erpk.openai.image_nodes import OpenAIImageEdit
        seen = {}
        with pytest.raises(ValueError, match="stop here"):
            asyncio.run(OpenAIImageEdit.execute(
                image=torch.zeros(1, 8, 8, 3), prompt="add a hat",
                client=self._recording_client("edit_image", seen),
            ))
        assert seen["model"] == "gpt-image-2.6-sunburst"
