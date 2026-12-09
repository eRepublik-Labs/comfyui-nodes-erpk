# ABOUTME: OpenAI API client using the official openai SDK
# ABOUTME: Handles authentication, chat completions, and image generation

import asyncio
import os
import configparser
import time
from dataclasses import dataclass
from typing import Dict, Any, List, Optional


@dataclass(frozen=True)
class ImageModel:
    """What one GPT Image model accepts, as measured against the live API."""

    # Highest quality tier; xhigh and max clamp down to it.
    max_quality: str
    transparent_background: bool
    # Any size in the gpt-image-2 envelope, checked before the call.
    custom_size: bool
    # False where the API answers 400 to the parameter.
    input_fidelity: bool
    # Takes complexity low/medium/high.
    complexity: bool
    # images.edit takes a `markup` layer of drawn marks.
    markup: bool
    # images.generate returns an animated GIF for output_format gif.
    gif: bool
    # images.generate returns SVG markup for output_format svg.
    svg: bool


class OpenAIClient:
    """
    Client for interacting with OpenAI API.

    Features:
    - Multi-source API key management (input -> env -> config)
    - All GPT models support
    - Text generation and vision capabilities
    - Image generation and editing with GPT Image models
    """

    # Available text/vision models
    MODELS = {
        "gpt-6.2-sol": "GPT-6.2 Sol (Default, 1.05M context, 128K output, $2/$10 per MTok)",
        "gpt-6.2-astra": "GPT-6.2 Astra (Top 6.2 tier, 1.05M context, 128K output, $8/$40 per MTok)",
        "gpt-6.1-sol": "GPT-6.1 Sol (1.05M context, 128K output, $2/$10 per MTok)",
        "gpt-6.1-terra": "GPT-6.1 Terra (Fast, efficient 6.1 tier, 1.05M context, 128K output, $1/$5 per MTok)",
        "gpt-5.6-sol": "GPT-5.6 Sol (Highest GPT-5.6 tier)",
        "gpt-5.6-terra": "GPT-5.6 Terra (Balanced GPT-5.6 tier)",
        "gpt-5.6-luna": "GPT-5.6 Luna (Fast, cost-efficient GPT-5.6 tier)",
        "gpt-6-astra": "GPT-6 Astra (Top tier above Sol, 1.05M context, $10/$50 per MTok)",
        "gpt-6-sol": "GPT-6 Sol (1.05M context, $2/$10 per MTok)",
        "gpt-6-luna": "GPT-6 Luna (Most efficient GPT-6 tier, 1.05M context, $0.10/$0.50 per MTok)",
        "chat-latest": "ChatGPT Instant (Non-reasoning, 400K context, $5/$30 per MTok)",
    }

    # The GPT Image models, the one source for what each accepts. Any other
    # model ID takes the legacy response_format path.
    # gpt-image-2 returns 400 "Transparent background is not supported for
    # this model." (measured 2026-10-01); both 2.5 models returned RGBA PNGs
    # with real alpha. gpt-image-2 and 2.5 reject input_fidelity (400
    # invalid_input_fidelity_model, measured 2026-09-21 despite the reference
    # naming only gpt-image-2); every model here shares gpt-image-2's size
    # envelope. Only 2.5 and 2.6 accept the xhigh and max quality tiers;
    # earlier models stop at high. On both 2.6 tiers (measured 2026-11-05): transparent background,
    # 1040x1040 and xhigh return 200 (max is documented, not probed);
    # input_fidelity 400s "does not support the 'input_fidelity' parameter";
    # complexity low/medium/high returns 200 on generate and edit, where 2.5
    # answers 400 "Complexity 'low' is not supported for this image model."
    # The docs name 2.5 and 2.6 for markup, but gpt-image-2 also returned 200
    # and placed the edit inside a circle drawn off-center on the markup layer
    # (measured 2026-11-05); an empty layer 400s "No actionable edit
    # annotations were found" on 2.5 and gpt-image-2. GIF output returns a
    # GIF89a on both 2.6 tiers; 2.5 and gpt-image-2 answer 400 "GIF output is
    # not enabled for the model '<id>'." (measured 2026-11-05). SVG output needs
    # svg.model, a text model that writes the markup (400 "SVG generation
    # requires 'svg.model'" without it); with gpt-6.1-sol both 2.6 tiers
    # returned "<svg" markup, and 2.5 and gpt-image-2 answer 400 "SVG output
    # is not supported for this model." (measured 2026-11-05).
    IMAGE_MODELS = {
        "gpt-image-2.6-sunburst": ImageModel(
            max_quality="max", transparent_background=True, custom_size=True, input_fidelity=False,
            complexity=True, markup=True, gif=True, svg=True,
        ),
        "gpt-image-2.6-flare": ImageModel(
            max_quality="max", transparent_background=True, custom_size=True, input_fidelity=False,
            complexity=True, markup=True, gif=True, svg=True,
        ),
        "gpt-image-2.5-sunburst": ImageModel(
            max_quality="max", transparent_background=True, custom_size=True, input_fidelity=False,
            complexity=False, markup=True, gif=False, svg=False,
        ),
        "gpt-image-2.5-flare": ImageModel(
            max_quality="max", transparent_background=True, custom_size=True, input_fidelity=False,
            complexity=False, markup=True, gif=False, svg=False,
        ),
        "gpt-image-2": ImageModel(
            max_quality="high", transparent_background=False, custom_size=True, input_fidelity=False,
            complexity=False, markup=True, gif=False, svg=False,
        ),
    }

    # gpt-image-2 size constraints (from OpenAI docs):
    # - max edge <= 3840px, both edges multiples of 16
    # - aspect ratio (long:short) <= 3:1
    # - total pixels between 655,360 and 8,294,400
    GPT_IMAGE_2_MIN_PIXELS = 655_360
    GPT_IMAGE_2_MAX_PIXELS = 8_294_400
    GPT_IMAGE_2_MAX_EDGE = 3840

    # Default configuration
    DEFAULT_MODEL = "gpt-6.2-sol"
    DEFAULT_MAX_TOKENS = 4096
    DEFAULT_TEMPERATURE = 0.7
    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 1.0

    # reasoning_effort values the API rejects for a model, clamped to low.
    # 'minimal' 400s on every reasoning model (measured 2026-09-23,
    # 2026-10-01, 2026-10-14, 2026-11-03, 2026-11-18).
    UNSUPPORTED_EFFORT = {
        "gpt-6.2-sol": {"minimal"},
        "gpt-6.2-astra": {"minimal"},
        "gpt-6.1-sol": {"minimal"},
        "gpt-6.1-terra": {"minimal"},
        "gpt-5.6-sol": {"minimal"},
        "gpt-5.6-terra": {"minimal"},
        "gpt-5.6-luna": {"minimal"},
        "gpt-6-astra": {"minimal"},
        "gpt-6-sol": {"minimal"},
        "gpt-6-luna": {"minimal"},
    }

    # Models that accept reasoning_effort "none", which switches reasoning
    # off. gpt-6.2-sol, gpt-6.2-astra, gpt-6.1-sol and gpt-6-astra return 400
    # for it, so there "none" is omitted and the model reasons at its default
    # (medium). With effort "none" these models also accept temperature and
    # top_p, which 400 at any other effort; stop still 400s (measured
    # 2026-10-14, gpt-6.1-terra 2026-11-03, gpt-6.2 tiers 2026-11-18).
    EFFORT_NONE_MODELS = {
        "gpt-6.1-terra",
        "gpt-6-sol", "gpt-6-luna",
        "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
    }

    # Models that apply each chat.completions service_tier (measured
    # 2026-12-09). 'fast' returned 200 on all eleven text models, but
    # chat-latest reported tier 'default': accepted, not applied. The gpt-5.6
    # tiers report a fast request as 'priority'; the gpt-6.x tiers report a
    # 'priority' request as 'fast'.
    # 'flex' returned 200 with tier 'flex' on the models below and 400 on the
    # gpt-6.2 tiers ("This model does not support service_tier=flex. Use
    # background=true with background_options.completion_window instead.")
    # and chat-latest ("Invalid service_tier argument"). gpt-6-sol returned
    # tier 'flex' on 2026-11-18 and no answer within 60 s on 2026-12-09; the
    # pricing page lists it among the Flex models.
    SERVICE_TIER_MODELS = {
        "fast": {
            "gpt-6.2-sol", "gpt-6.2-astra",
            "gpt-6.1-sol", "gpt-6.1-terra",
            "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
            "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
        },
        "flex": {
            "gpt-6.1-sol", "gpt-6.1-terra",
            "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
            "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
        },
    }

    # Codes the API uses to refuse on safety grounds. The images endpoints
    # return moderation_blocked; the chat path has long reported
    # content_policy_violation.
    MODERATION_CODES = ("moderation_blocked", "content_policy_violation")

    @classmethod
    def _moderation_block(cls, error):
        """Return the refusal's detail, or None when the error is something else.

        Detail carries `stage` ("input" when the prompt was refused, "output"
        when the finished image was) and coarse `categories`. Both are
        optional in the response, so both may be absent.
        """
        if getattr(error, "code", None) not in cls.MODERATION_CODES:
            return None

        details = {}
        body = getattr(error, "body", None)
        if isinstance(body, dict):
            inner = body.get("error")
            if isinstance(inner, dict) and isinstance(inner.get("moderation_details"), dict):
                details = inner["moderation_details"]

        return {
            "code": getattr(error, "code", None),
            "stage": details.get("moderation_stage"),
            "categories": list(details.get("categories") or []),
            "message": str(error),
        }

    @staticmethod
    def _moderation_message(block) -> str:
        """Compose the sentence a node shows when a request is refused."""
        stage = block.get("stage")
        where = {
            "input": "The prompt was refused",
            "output": "The prompt passed but the generated image was refused",
        }.get(stage, "The request was refused")

        parts = [f"{where} by OpenAI's safety system."]
        if block.get("categories"):
            parts.append(f"Categories: {', '.join(block['categories'])}.")
        if stage == "output":
            parts.append("Rewording may not help; try a different subject.")
        elif stage == "input":
            parts.append("Try rewording the prompt.")
        parts.append(block.get("message", ""))
        return " ".join(p for p in parts if p)

    @classmethod
    def _effort_for(cls, model: str, effort: str) -> Optional[str]:
        """The reasoning_effort to send, or None to omit it.

        'default' is always omitted, leaving the effort to the model. 'none' is
        omitted on models that reject it; other rejected values clamp to low.
        """
        if effort == "default":
            return None
        if effort == "none" and model not in cls.EFFORT_NONE_MODELS:
            return None
        if effort in cls.UNSUPPORTED_EFFORT.get(model, ()):
            print(f"[OpenAI] {model} does not support reasoning_effort '{effort}'; using 'low'")
            return "low"
        return effort

    @classmethod
    def _service_tier_for(cls, model: str, tier: Optional[str]) -> Optional[str]:
        """The service_tier to send, or None to omit it; raises before the call on a model that does not apply it.

        'auto' (or no tier) is omitted; the API then reports tier 'default'.
        """
        if tier is None or tier == "auto":
            return None
        accepting = cls.SERVICE_TIER_MODELS[tier]
        if model not in accepting:
            raise ValueError(
                f"{model} does not support service_tier '{tier}'. "
                f"Models that accept it: {', '.join(m for m in cls.MODELS if m in accepting)}."
            )
        return tier

    @classmethod
    def _models_where(cls, accepts) -> str:
        """The table's models for which accepts(caps) holds, sorted, for a refusal message."""
        return ", ".join(sorted(m for m, caps in cls.IMAGE_MODELS.items() if accepts(caps)))

    QUALITY_TIERS = ("low", "medium", "high", "xhigh", "max")

    @classmethod
    def _quality_for(cls, model: str, quality: str) -> str:
        """Clamp a tier above the model's ceiling down to it; models outside the table stop at high."""
        caps = cls.IMAGE_MODELS.get(model)
        ceiling = caps.max_quality if caps else "high"
        if quality in cls.QUALITY_TIERS and cls.QUALITY_TIERS.index(quality) > cls.QUALITY_TIERS.index(ceiling):
            print(f"[OpenAI] {model} supports quality up to '{ceiling}'; using '{ceiling}' instead of '{quality}'")
            return ceiling
        return quality

    @classmethod
    def _complexity_for(cls, model: str, complexity: str) -> Optional[str]:
        """The complexity to send, or None to omit it: auto, and any value on a model without complexity."""
        if complexity == "auto":
            return None
        caps = cls.IMAGE_MODELS.get(model)
        if not (caps and caps.complexity):
            print(f"[OpenAI] {model} does not support complexity; omitting '{complexity}'")
            return None
        return complexity

    @staticmethod
    def _output_format_params(output_format: str, output_compression: int) -> Dict[str, Any]:
        """images.generate / images.edit params for the output file format.

        png is the API default and takes no compression, so it sends nothing;
        output_compression applies only to jpeg and webp.
        """
        if output_format in ("jpeg", "webp"):
            return {"output_format": output_format, "output_compression": output_compression}
        if output_format in ("gif", "svg"):
            return {"output_format": output_format}
        return {}

    @classmethod
    def _svg_body(cls, model: str, svg_model: Optional[str]) -> Dict[str, Any]:
        """The body field of an SVG request, raising before the call when the API would refuse it."""
        caps = cls.IMAGE_MODELS.get(model)
        if not (caps and caps.svg):
            raise ValueError(
                f"{model} does not support output_format='svg'. Use {cls._models_where(lambda c: c.svg)}.")
        if not svg_model:
            raise ValueError("output_format='svg' needs svg_model, the text model that writes the SVG markup.")
        return {"svg": {"model": svg_model}}

    @classmethod
    def _gif_body(cls, model: str, frame_count: Optional[int], frame_duration_ms: Optional[int]) -> Dict[str, Any]:
        """The body fields of a GIF request, raising before the call on a model without GIF output."""
        caps = cls.IMAGE_MODELS.get(model)
        if not (caps and caps.gif):
            raise ValueError(
                f"{model} does not support output_format='gif'. "
                f"Use {cls._models_where(lambda c: c.gif)}, or pick png, jpeg or webp."
            )
        body = {}
        if frame_count is not None:
            body["frame_count"] = frame_count
        if frame_duration_ms is not None:
            body["frame_duration_ms"] = frame_duration_ms
        return body

    # Models that use max_completion_tokens instead of max_tokens
    NEW_TOKEN_PARAM_MODELS = {
        "gpt-6.2-sol", "gpt-6.2-astra",
        "gpt-6.1-sol", "gpt-6.1-terra",
        "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
        "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
        "chat-latest",
    }

    # Reasoning models that support reasoning_effort parameter
    REASONING_MODELS = {
        "gpt-6.2-sol", "gpt-6.2-astra",
        "gpt-6.1-sol", "gpt-6.1-terra",
        "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
        "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
    }

    # Models that reject temperature, top_p and stop on chat.completions.
    # temperature other than 1 400s ("Only the default (1) value is
    # supported") and top_p/stop 400 as unsupported_parameter (measured on
    # gpt-6.1-sol and chat-latest 2026-10-01, gpt-6 tiers 2026-09-23, and on
    # all nine text models, gpt-6.1-terra and the gpt-5.6 tiers included,
    # 2026-11-03; gpt-6.2-sol and gpt-6.2-astra 2026-11-18).
    # chat-latest is here but not in REASONING_MODELS: it rejects sampling
    # params yet takes no reasoning_effort either.
    NO_SAMPLING_MODELS = {
        "gpt-6.2-sol", "gpt-6.2-astra",
        "gpt-6.1-sol", "gpt-6.1-terra",
        "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
        "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
        "chat-latest",
    }

    # Models that accept the `verbosity` parameter (gpt-5.x and gpt-6 families).
    # When the user selects "default", we omit the param so the model picks its
    # own default. Sending verbosity to a model that doesn't support it returns
    # 400, so we silently drop it for older families.
    VERBOSITY_MODELS = {
        "gpt-6.2-sol", "gpt-6.2-astra",
        "gpt-6.1-sol", "gpt-6.1-terra",
        "gpt-6-astra", "gpt-6-sol", "gpt-6-luna",
        "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna",
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = DEFAULT_MODEL,
        config_path: Optional[str] = None
    ):
        """
        Initialize OpenAI API client.

        Args:
            api_key: OpenAI API key (optional, will check env/config)
            model: OpenAI model to use
            config_path: Path to config.ini file
        """
        self.model_name = model

        # Resolve API key from multiple sources
        self.api_key = self._resolve_api_key(api_key, config_path)

        # Import openai here to avoid import errors if not installed
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "openai package is required. Install with: pip install openai>=1.0.0"
            )

        # Initialize the client
        self.client = OpenAI(api_key=self.api_key)

        # Store configuration for later use
        self.system_instruction = None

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
            settings_key = get_comfy_setting("ERPK.OPENAI_API_KEY")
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
            if "openai" in config and "api_key" in config["openai"]:
                return config["openai"]["api_key"]

        raise ValueError(
            "No API key found. Please provide via:\n"
            "1. ComfyUI Settings (Settings > ERPK > API Keys)\n"
            "2. api_key parameter\n"
            "3. config.ini file in openai/ directory"
        )

    def update_config(self, system_instruction: Optional[str] = None):
        """
        Update client configuration.

        Args:
            system_instruction: System-level instruction for the model
        """
        if system_instruction:
            self.system_instruction = system_instruction

    def _generate_content_sync(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        model: Optional[str] = None,
        top_p: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
        response_format: Optional[Dict] = None,
        seed: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        verbosity: Optional[str] = None,
        service_tier: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        from openai import APIError, RateLimitError, APIConnectionError

        max_tokens = max_tokens or self.DEFAULT_MAX_TOKENS
        temperature = temperature if temperature is not None else self.DEFAULT_TEMPERATURE
        model_to_use = model or self.model_name

        # Build messages
        messages = []

        # Add system instruction if set
        if self.system_instruction:
            messages.append({"role": "system", "content": self.system_instruction})

        # Build user message content
        if images:
            # Multimodal message with images
            content = []
            for img_data in images:
                content.append({
                    "type": "image_url",
                    "image_url": img_data
                })
            content.append({"type": "text", "text": prompt})
            messages.append({"role": "user", "content": content})
        else:
            # Text-only message
            messages.append({"role": "user", "content": prompt})

        # Build request parameters
        params = {
            "model": model_to_use,
            "messages": messages,
        }

        # Use correct token parameter based on model
        if model_to_use in self.NEW_TOKEN_PARAM_MODELS:
            params["max_completion_tokens"] = max_tokens
        else:
            params["max_tokens"] = max_tokens

        effort = None
        if reasoning_effort and model_to_use in self.REASONING_MODELS:
            effort = self._effort_for(model_to_use, reasoning_effort)
        if effort:
            params["reasoning_effort"] = effort

        if model_to_use not in self.NO_SAMPLING_MODELS:
            params["temperature"] = temperature
            if top_p is not None:
                params["top_p"] = top_p
            if stop_sequences:
                params["stop"] = stop_sequences
        elif effort == "none":
            params["temperature"] = temperature
            if top_p is not None:
                params["top_p"] = top_p

        if verbosity and verbosity != "default" and model_to_use in self.VERBOSITY_MODELS:
            params["verbosity"] = verbosity

        if response_format:
            params["response_format"] = response_format

        if seed is not None:
            params["seed"] = seed

        tier = self._service_tier_for(model_to_use, service_tier)
        if tier:
            params["service_tier"] = tier

        # Retry logic with exponential backoff
        retry_delay = self.INITIAL_RETRY_DELAY
        last_exception = None

        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(**params)

                # Extract text from response
                text = response.choices[0].message.content or ""
                finish_reason = response.choices[0].finish_reason
                reported_tier = response.service_tier
                print(f"[OpenAI] {model_to_use} served on service_tier '{reported_tier}'")

                return {
                    "text": text,
                    "blocked": False,
                    "finish_reason": finish_reason,
                    "usage": {
                        "input_tokens": response.usage.prompt_tokens,
                        "output_tokens": response.usage.completion_tokens,
                    },
                    "service_tier": reported_tier,
                }

            except RateLimitError as e:
                last_exception = e
                if attempt < self.MAX_RETRIES - 1:
                    print(f"[OpenAI] Rate limit hit, retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                    retry_delay *= 2

            except APIConnectionError as e:
                last_exception = e
                if attempt < self.MAX_RETRIES - 1:
                    print(f"[OpenAI] Connection error, retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                    retry_delay *= 2

            except APIError as e:
                block = self._moderation_block(e)
                if block:
                    return {
                        "text": "",
                        "blocked": True,
                        "finish_reason": "CONTENT_FILTER",
                        "error": self._moderation_message(block),
                        "moderation_stage": block["stage"],
                        "moderation_categories": block["categories"],
                    }
                last_exception = e
                if attempt < self.MAX_RETRIES - 1:
                    print(f"[OpenAI] API error, retrying in {retry_delay}s...")
                    time.sleep(retry_delay)
                    retry_delay *= 2

        # All retries exhausted
        raise Exception(f"Request failed after {self.MAX_RETRIES} attempts: {last_exception}")

    async def generate_content(
        self,
        prompt: str,
        images: Optional[List[Dict[str, Any]]] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        model: Optional[str] = None,
        top_p: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
        response_format: Optional[Dict] = None,
        seed: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        verbosity: Optional[str] = None,
        service_tier: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate content using OpenAI API.

        Args:
            prompt: Text prompt
            images: Optional list of image data dicts for vision tasks
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-2.0)
            model: Optional model override (uses client default if not specified)
            top_p: Nucleus sampling threshold (None to disable)
            stop_sequences: List of sequences where generation stops
            response_format: Output format (e.g., {"type": "json_object"})
            reasoning_effort: Reasoning depth for reasoning models
                (none/minimal/low/medium/high/xhigh). Silently dropped for non-reasoning
                models; 'none' is omitted where the model rejects it.
            service_tier: 'auto' (or None) omits it; 'fast' or 'flex' is sent
                where the model applies it and raises ValueError before the
                call where it does not (SERVICE_TIER_MODELS).
            **kwargs: Additional parameters

        Returns:
            Response dict with 'text' and metadata
        """
        return await asyncio.to_thread(
            self._generate_content_sync, prompt,
            images=images, max_tokens=max_tokens, temperature=temperature,
            model=model, top_p=top_p, stop_sequences=stop_sequences,
            response_format=response_format, seed=seed,
            reasoning_effort=reasoning_effort, verbosity=verbosity,
            service_tier=service_tier, **kwargs
        )

    def _chat_sync(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        model: Optional[str] = None,
        top_p: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
        response_format: Optional[Dict] = None,
        seed: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        verbosity: Optional[str] = None,
        service_tier: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a chat completion request with full message history.

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-2.0)
            model: Optional model override
            top_p: Nucleus sampling threshold
            stop_sequences: List of stop sequences
            response_format: Output format specification
            reasoning_effort: Reasoning depth for reasoning models
                (none/minimal/low/medium/high/xhigh). Silently dropped for non-reasoning
                models; 'none' is omitted where the model rejects it.
            service_tier: 'auto' (or None) omits it; 'fast' or 'flex' is sent
                where the model applies it and raises ValueError before the
                call where it does not (SERVICE_TIER_MODELS).
            **kwargs: Additional parameters

        Returns:
            Response dict with 'text' and metadata
        """
        from openai import APIError, RateLimitError, APIConnectionError

        max_tokens = max_tokens or self.DEFAULT_MAX_TOKENS
        temperature = temperature if temperature is not None else self.DEFAULT_TEMPERATURE
        model_to_use = model or self.model_name

        # Prepend system instruction if set and not already in messages
        full_messages = list(messages)
        if self.system_instruction:
            if not full_messages or full_messages[0].get("role") != "system":
                full_messages.insert(0, {"role": "system", "content": self.system_instruction})

        # Build request parameters
        params = {
            "model": model_to_use,
            "messages": full_messages,
        }

        # Use correct token parameter based on model
        if model_to_use in self.NEW_TOKEN_PARAM_MODELS:
            params["max_completion_tokens"] = max_tokens
        else:
            params["max_tokens"] = max_tokens

        effort = None
        if reasoning_effort and model_to_use in self.REASONING_MODELS:
            effort = self._effort_for(model_to_use, reasoning_effort)
        if effort:
            params["reasoning_effort"] = effort

        if model_to_use not in self.NO_SAMPLING_MODELS:
            params["temperature"] = temperature
            if top_p is not None:
                params["top_p"] = top_p
            if stop_sequences:
                params["stop"] = stop_sequences
        elif effort == "none":
            params["temperature"] = temperature
            if top_p is not None:
                params["top_p"] = top_p

        if verbosity and verbosity != "default" and model_to_use in self.VERBOSITY_MODELS:
            params["verbosity"] = verbosity

        if response_format:
            params["response_format"] = response_format

        if seed is not None:
            params["seed"] = seed

        tier = self._service_tier_for(model_to_use, service_tier)
        if tier:
            params["service_tier"] = tier

        # Retry logic
        retry_delay = self.INITIAL_RETRY_DELAY
        last_exception = None

        for attempt in range(self.MAX_RETRIES):
            try:
                response = self.client.chat.completions.create(**params)

                text = response.choices[0].message.content or ""
                finish_reason = response.choices[0].finish_reason
                reported_tier = response.service_tier
                print(f"[OpenAI] {model_to_use} served on service_tier '{reported_tier}'")

                return {
                    "text": text,
                    "blocked": False,
                    "finish_reason": finish_reason,
                    "usage": {
                        "input_tokens": response.usage.prompt_tokens,
                        "output_tokens": response.usage.completion_tokens,
                    },
                    "service_tier": reported_tier,
                }

            except RateLimitError as e:
                last_exception = e
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2

            except (APIConnectionError, APIError) as e:
                last_exception = e
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2

        raise Exception(f"Chat request failed after {self.MAX_RETRIES} attempts: {last_exception}")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        model: Optional[str] = None,
        top_p: Optional[float] = None,
        stop_sequences: Optional[List[str]] = None,
        response_format: Optional[Dict] = None,
        seed: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        verbosity: Optional[str] = None,
        service_tier: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send a chat completion request with full message history.

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0-2.0)
            model: Optional model override
            top_p: Nucleus sampling threshold
            stop_sequences: List of stop sequences
            response_format: Output format specification
            reasoning_effort: Reasoning depth for reasoning models
                (none/minimal/low/medium/high/xhigh). Silently dropped for non-reasoning
                models; 'none' is omitted where the model rejects it.
            service_tier: 'auto' (or None) omits it; 'fast' or 'flex' is sent
                where the model applies it and raises ValueError before the
                call where it does not (SERVICE_TIER_MODELS).
            **kwargs: Additional parameters

        Returns:
            Response dict with 'text' and metadata
        """
        return await asyncio.to_thread(
            self._chat_sync, messages,
            max_tokens=max_tokens, temperature=temperature, model=model,
            top_p=top_p, stop_sequences=stop_sequences, response_format=response_format,
            seed=seed, reasoning_effort=reasoning_effort, verbosity=verbosity,
            service_tier=service_tier, **kwargs
        )

    @classmethod
    def _check_background(cls, model: str, background: str, output_format: str) -> None:
        """Raise before the call when the API would reject the background (400)."""
        if background != "transparent":
            return
        caps = cls.IMAGE_MODELS.get(model)
        if not (caps and caps.transparent_background):
            raise ValueError(
                f"{model} does not support background='transparent'. "
                f"Use {cls._models_where(lambda c: c.transparent_background)}, or set background to auto or opaque."
            )
        if output_format == "jpeg":
            raise ValueError(
                "background='transparent' cannot be used with output_format='jpeg', "
                "which has no alpha channel. Use png or webp, or set background to auto or opaque."
            )

    def _generate_image_sync(
        self,
        prompt: str,
        model: str = "gpt-image-2",
        size: str = "1024x1024",
        quality: str = "auto",
        background: str = "auto",
        moderation: str = "auto",
        n: int = 1,
        output_format: str = "png",
        output_compression: int = 100,
        complexity: str = "auto",
        frame_count: Optional[int] = None,
        frame_duration_ms: Optional[int] = None,
        svg_model: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate an image using OpenAI's image generation API.

        Args:
            prompt: Text description of image to generate
            model: Image model (a key of IMAGE_MODELS)
            size: Image size (1024x1024, 1024x1536, 1536x1024, etc.)
            quality: Image quality (auto, low, medium, high; xhigh/max on GPT Image 2.5 and 2.6)
            background: Background type (auto, transparent, opaque - GPT Image models only)
            n: Number of images to generate
            complexity: auto (omitted), low, medium or high; dropped on models without it
            frame_count, frame_duration_ms: GIF frames per animation and frame
                length, sent only when output_format is gif; None leaves the
                API default (9 frames, 200 ms)
            svg_model: the text model that writes the markup; required when
                output_format is svg, which also needs n=1
            **kwargs: Additional parameters

        Returns:
            Dict with 'images' (list of base64 data, one animated GIF each for
            gif, base64 SVG markup for svg) and metadata
        """
        from openai import APIError

        caps = self.IMAGE_MODELS.get(model)
        if caps and caps.custom_size:
            self._validate_size_for_gpt_image_2(size, model)

        params = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "n": n,
        }

        if caps:
            if quality != "auto":
                params["quality"] = self._quality_for(model, quality)
            if background != "auto":
                self._check_background(model, background, output_format)
                params["background"] = background
            if moderation != "auto":
                params["moderation"] = moderation
            params.update(self._output_format_params(output_format, output_compression))
            # Images.generate() has no `complexity`, `frame_count`,
            # `frame_duration_ms` or `svg` keyword in SDK 2.15.
            extra_body = {}
            level = self._complexity_for(model, complexity)
            if level:
                extra_body["complexity"] = level
            if output_format == "gif":
                extra_body.update(self._gif_body(model, frame_count, frame_duration_ms))
            if output_format == "svg":
                extra_body.update(self._svg_body(model, svg_model))
            if extra_body:
                params["extra_body"] = extra_body
            # GPT Image models always return base64, do not accept response_format
        else:
            params["response_format"] = "b64_json"

        try:
            response = self.client.images.generate(**params)

            images = []
            for img in response.data:
                if hasattr(img, 'b64_json') and img.b64_json:
                    images.append(img.b64_json)

            return {
                "images": images,
                "revised_prompt": response.data[0].revised_prompt if hasattr(response.data[0], 'revised_prompt') else None
            }

        except APIError as e:
            block = self._moderation_block(e)
            if block:
                return {
                    "images": [],
                    "blocked": True,
                    "error": self._moderation_message(block),
                    "moderation_stage": block["stage"],
                    "moderation_categories": block["categories"],
                }
            # The API tiles GIF frames onto one sheet and refuses a size no
            # sheet fits; size auto picks a frame size that fits (512x512 for
            # 9 and 16 frames, measured 2026-11-18).
            if output_format == "gif" and "No supported sheet fits" in str(e):
                raise ValueError(
                    f"{e} GIF frames share one sheet, and no sheet fits this size. Set size to auto."
                ) from e
            raise

    async def generate_image(
        self,
        prompt: str,
        model: str = "gpt-image-2",
        size: str = "1024x1024",
        quality: str = "auto",
        background: str = "auto",
        moderation: str = "auto",
        n: int = 1,
        output_format: str = "png",
        output_compression: int = 100,
        complexity: str = "auto",
        frame_count: Optional[int] = None,
        frame_duration_ms: Optional[int] = None,
        svg_model: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate an image using OpenAI's image generation API.

        Args:
            prompt: Text description of image to generate
            model: Image model (a key of IMAGE_MODELS)
            size: Image size (1024x1024, 1024x1536, 1536x1024, etc.)
            quality: Image quality (auto, low, medium, high; xhigh/max on GPT Image 2.5 and 2.6)
            background: Background type (auto, transparent, opaque - GPT Image models only)
            n: Number of images to generate
            complexity: auto (omitted), low, medium or high; dropped on models without it
            frame_count, frame_duration_ms: GIF frames per animation and frame
                length, sent only when output_format is gif; None leaves the
                API default (9 frames, 200 ms)
            svg_model: the text model that writes the markup; required when
                output_format is svg, which also needs n=1
            **kwargs: Additional parameters

        Returns:
            Dict with 'images' (list of base64 data, one animated GIF each for
            gif, base64 SVG markup for svg) and metadata
        """
        return await asyncio.to_thread(
            self._generate_image_sync, prompt,
            model=model, size=size, quality=quality,
            background=background, moderation=moderation, n=n,
            output_format=output_format, output_compression=output_compression,
            complexity=complexity, frame_count=frame_count,
            frame_duration_ms=frame_duration_ms, svg_model=svg_model, **kwargs
        )

    def _validate_size_for_gpt_image_2(self, size: str, model: str = "gpt-image-2"):
        """Raise ValueError with a clear, actionable message if `size` doesn't
        meet gpt-image-2's constraints. Called before the API call so users
        get a friendly preflight error instead of a raw 400.
        """
        if size in (None, "", "auto"):
            return  # auto means "let the model choose"; nothing to validate

        try:
            parts = size.lower().split("x")
            width = int(parts[0])
            height = int(parts[1])
        except (ValueError, IndexError):
            return  # malformed size — let the API surface its own error

        if max(width, height) > self.GPT_IMAGE_2_MAX_EDGE:
            raise ValueError(
                f"{model} requires max edge <= {self.GPT_IMAGE_2_MAX_EDGE}px. "
                f"You requested {size} (max edge = {max(width, height)}px)."
            )
        if width % 16 != 0 or height % 16 != 0:
            raise ValueError(
                f"{model} requires both edges to be multiples of 16. "
                f"You requested {size}. Try rounding to nearest 16 "
                f"(e.g., 1024x1024, 1536x1024)."
            )
        long_edge = max(width, height)
        short_edge = min(width, height)
        if short_edge == 0 or (long_edge / short_edge) > 3:
            raise ValueError(
                f"{model} requires aspect ratio (long:short) <= 3:1. "
                f"You requested {size} ({long_edge}:{short_edge})."
            )
        pixels = width * height
        if pixels < self.GPT_IMAGE_2_MIN_PIXELS:
            raise ValueError(
                f"{model} requires at least {self.GPT_IMAGE_2_MIN_PIXELS:,} "
                f"total pixels. You requested {size} = {pixels:,} pixels. "
                f"Pick a larger size (e.g., 1024x1024 = 1,048,576 pixels); "
                f"no GPT Image model returns below 1024x1024."
            )
        if pixels > self.GPT_IMAGE_2_MAX_PIXELS:
            raise ValueError(
                f"{model} max is {self.GPT_IMAGE_2_MAX_PIXELS:,} total pixels. "
                f"You requested {size} = {pixels:,} pixels."
            )

    def _generate_image_via_responses_sync(
        self,
        prompt: str,
        mainline_model: str = DEFAULT_MODEL,
        image_model: str = "gpt-image-2",
        reasoning_effort: str = "default",
        size: str = "auto",
        quality: str = "auto",
        background: str = "auto",
        output_format: str = "png",
        moderation: str = "auto",
        enable_web_search: bool = False,
        action: str = "auto",
        verbosity: str = "default",
        reasoning_mode: str = "standard",
        output_compression: int = 100,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate an image via the Responses API with the image_generation tool.

        Adds reasoning effort and optional web search on top of the standard
        image params. The mainline (text/reasoning) model revises the prompt
        before the image model renders. Returns dict with 'images' (list of
        base64 strings), 'revised_prompt', and 'reasoning_summary'.

        Source: https://developers.openai.com/api/docs/guides/responses
        """
        from openai import APIError

        # Preflight: gpt-image-2 size constraints apply regardless of endpoint
        caps = self.IMAGE_MODELS.get(image_model)
        if caps and caps.custom_size:
            self._validate_size_for_gpt_image_2(size)

        # Build the image_generation tool config
        image_tool = {
            "type": "image_generation",
            "model": image_model,
            "action": action,
        }
        if size and size != "auto":
            image_tool["size"] = size
        if quality != "auto":
            image_tool["quality"] = self._quality_for(image_model, quality)
        image_tool.update(self._output_format_params(output_format, output_compression))
        if moderation != "auto":
            image_tool["moderation"] = moderation
        if background != "auto":
            self._check_background(image_model, background, output_format)
            image_tool["background"] = background

        tools = [image_tool]
        if enable_web_search:
            tools.append({"type": "web_search"})

        request_params = {
            "model": mainline_model,
            "input": prompt,
            "tools": tools,
        }

        # The Responses API takes an `instructions` parameter and honours it,
        # so a client configured by the System Instruction node steers the
        # mainline model here. The images endpoints have no equivalent field.
        if self.system_instruction and self.system_instruction.strip():
            request_params["instructions"] = self.system_instruction

        reasoning = {}
        effort = None
        if reasoning_effort and mainline_model in self.REASONING_MODELS:
            effort = self._effort_for(mainline_model, reasoning_effort)
        if effort:
            reasoning = {"effort": effort, "summary": "auto"}
        # Pro mode (Responses only) also works without an effort, which then
        # defaults to medium.
        if reasoning_mode == "pro" and mainline_model in self.REASONING_MODELS:
            reasoning["mode"] = "pro"
        if reasoning:
            request_params["reasoning"] = reasoning

        # The Responses API takes verbosity under `text`; a top-level field is
        # a TypeError in the SDK and a 400 on the server.
        if verbosity and verbosity != "default" and mainline_model in self.VERBOSITY_MODELS:
            request_params["text"] = {"verbosity": verbosity}

        try:
            response = self.client.responses.create(**request_params)

            images = []
            revised_prompts = []
            reasoning_summaries = []
            outputs = getattr(response, "output", None) or []
            for output in outputs:
                out_type = getattr(output, "type", None)
                if out_type == "image_generation_call":
                    result = getattr(output, "result", None)
                    if result:
                        images.append(result)
                    revised = getattr(output, "revised_prompt", None)
                    if revised:
                        revised_prompts.append(revised)
                elif out_type == "reasoning":
                    for part in getattr(output, "summary", []) or []:
                        text = getattr(part, "text", None)
                        if text is None and isinstance(part, dict):
                            text = part.get("text")
                        if text:
                            reasoning_summaries.append(text)

            return {
                "images": images,
                "revised_prompt": "\n\n".join(revised_prompts),
                "reasoning_summary": "\n\n".join(reasoning_summaries),
            }

        except APIError as e:
            block = self._moderation_block(e)
            if block:
                return {
                    "images": [],
                    "blocked": True,
                    "error": self._moderation_message(block),
                    "moderation_stage": block["stage"],
                    "moderation_categories": block["categories"],
                    "revised_prompt": "",
                    "reasoning_summary": "",
                }
            raise

    async def generate_image_via_responses(
        self,
        prompt: str,
        mainline_model: str = DEFAULT_MODEL,
        image_model: str = "gpt-image-2",
        reasoning_effort: str = "default",
        size: str = "auto",
        quality: str = "auto",
        background: str = "auto",
        output_format: str = "png",
        moderation: str = "auto",
        enable_web_search: bool = False,
        action: str = "auto",
        verbosity: str = "default",
        reasoning_mode: str = "standard",
        output_compression: int = 100,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Generate an image via the Responses API with the image_generation tool.

        Adds reasoning effort and optional web search on top of the standard
        image params. The mainline (text/reasoning) model revises the prompt
        before the image model renders. Returns dict with 'images' (list of
        base64 strings), 'revised_prompt', and 'reasoning_summary'.

        Source: https://developers.openai.com/api/docs/guides/responses
        """
        return await asyncio.to_thread(
            self._generate_image_via_responses_sync, prompt,
            mainline_model=mainline_model, image_model=image_model,
            reasoning_effort=reasoning_effort, size=size, quality=quality,
            background=background, output_format=output_format,
            moderation=moderation, enable_web_search=enable_web_search,
            action=action, verbosity=verbosity, reasoning_mode=reasoning_mode,
            output_compression=output_compression, **kwargs
        )

    @classmethod
    def _check_markup(cls, model: str, mask_data: Optional[bytes]) -> None:
        """Raise before the call when images.edit would refuse the markup layer."""
        caps = cls.IMAGE_MODELS.get(model)
        if not (caps and caps.markup):
            raise ValueError(
                f"{model} does not take a markup layer. Use {cls._models_where(lambda c: c.markup)}.")
        if mask_data:
            raise ValueError("A markup layer cannot be combined with a mask; send one or the other.")

    def _post_markup_edit(self, params: Dict[str, Any], markup_data: bytes):
        """images.edit with a markup layer, a file field SDK 2.15's Images.edit() has no keyword for.

        Sends the same multipart request through the client's own post(), so the
        key, base URL, timeout and retries are those images.edit uses.
        """
        from openai.types import ImagesResponse

        body = {k: v for k, v in params.items() if k not in ("image", "extra_body")}
        body.update(params.get("extra_body", {}))
        image = params["image"]
        files = [("image[]", f) for f in image] if isinstance(image, list) else [("image", image)]
        files.append(("markup", ("markup.png", markup_data, "image/png")))
        return self.client.post(
            "/images/edits",
            cast_to=ImagesResponse,
            body=body,
            files=files,
            options={"headers": {"Content-Type": "multipart/form-data"}},
        )

    def _edit_image_sync(
        self,
        image_data,
        prompt: str,
        mask_data: Optional[bytes] = None,
        model: str = "gpt-image-2",
        size: str = "1024x1024",
        quality: str = "auto",
        moderation: str = "auto",
        n: int = 1,
        background: str = "auto",
        input_fidelity: str = "auto",
        output_format: str = "png",
        output_compression: int = 100,
        complexity: str = "auto",
        markup_data: Optional[bytes] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Edit an image using OpenAI's image editing API.

        Args:
            image_data: Original image(s) as PNG bytes. Accepts either a single
                `bytes` value OR a list of `bytes` for multi-image editing
                (gpt-image-2 supports up to 16 reference images for character
                and scene continuity).
            prompt: Text description of desired edits
            mask_data: Optional mask as bytes (PNG with transparency). When
                multiple images are provided, mask applies to the first image.
            markup_data: Optional markup layer as an RGBA PNG the size of the
                first image: drawn marks opaque, the rest transparent. Cannot
                be combined with mask_data.
            model: Image model (gpt-image-2 recommended)
            size: Output image size
            quality: Image quality (GPT Image models only)
            n: Number of images to generate
            complexity: auto (omitted), low, medium or high; dropped on models without it
            **kwargs: Additional parameters

        Returns:
            Dict with 'images' (list of base64 data) and metadata
        """
        from openai import APIError

        # Normalize to list for uniform handling
        if isinstance(image_data, (bytes, bytearray)):
            image_list = [bytes(image_data)]
        else:
            image_list = [bytes(b) for b in image_data]

        if not image_list:
            raise ValueError("edit_image requires at least one image")

        if markup_data is not None:
            self._check_markup(model, mask_data)

        # images.edit shares the generation size envelope on these models
        # (measured 2026-09-21: 512x512 and 256x256 400 as "below the current
        # minimum pixel budget", 1536x864 is accepted).
        caps = self.IMAGE_MODELS.get(model)
        if caps and caps.custom_size:
            self._validate_size_for_gpt_image_2(size, model)

        # Single image uses singular multipart field; multi-image uses array.
        # The OpenAI SDK accepts either shape on the `image` parameter.
        if len(image_list) == 1:
            image_param = ("image.png", image_list[0], "image/png")
        else:
            image_param = [
                (f"image_{i}.png", data, "image/png")
                for i, data in enumerate(image_list)
            ]

        params = {
            "model": model,
            "image": image_param,
            "prompt": prompt,
            "size": size,
            "n": n,
        }

        # Add mask if provided (applied to first image for multi-image edits)
        if mask_data:
            mask_file = ("mask.png", mask_data, "image/png")
            params["mask"] = mask_file

        if caps:
            # GPT Image models always return base64, do not accept response_format
            if quality != "auto":
                params["quality"] = self._quality_for(model, quality)
            # Images.edit() has no `moderation` or `complexity` keyword in SDK
            # 2.15, though the endpoint takes both (it validates moderation
            # auto/low), so they go in the request body directly.
            extra_body = {}
            if moderation != "auto":
                extra_body["moderation"] = moderation
            level = self._complexity_for(model, complexity)
            if level:
                extra_body["complexity"] = level
            if extra_body:
                params["extra_body"] = extra_body
            if background and background != "auto":
                self._check_background(model, background, output_format)
                params["background"] = background
            if input_fidelity and input_fidelity != "auto" and caps.input_fidelity:
                params["input_fidelity"] = input_fidelity
            params.update(self._output_format_params(output_format, output_compression))
        else:
            params["response_format"] = "b64_json"

        try:
            if markup_data is None:
                response = self.client.images.edit(**params)
            else:
                response = self._post_markup_edit(params, markup_data)

            images = []
            for img in response.data:
                if hasattr(img, 'b64_json') and img.b64_json:
                    images.append(img.b64_json)

            return {"images": images}

        except APIError as e:
            block = self._moderation_block(e)
            if block:
                return {
                    "images": [],
                    "blocked": True,
                    "error": self._moderation_message(block),
                    "moderation_stage": block["stage"],
                    "moderation_categories": block["categories"],
                }
            raise

    async def edit_image(
        self,
        image_data,
        prompt: str,
        mask_data: Optional[bytes] = None,
        model: str = "gpt-image-2",
        size: str = "1024x1024",
        quality: str = "auto",
        moderation: str = "auto",
        n: int = 1,
        background: str = "auto",
        input_fidelity: str = "auto",
        output_format: str = "png",
        output_compression: int = 100,
        complexity: str = "auto",
        markup_data: Optional[bytes] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Edit an image using OpenAI's image editing API.

        Args:
            image_data: Original image(s) as PNG bytes. Accepts either a single
                `bytes` value OR a list of `bytes` for multi-image editing
                (gpt-image-2 supports up to 16 reference images for character
                and scene continuity).
            prompt: Text description of desired edits
            mask_data: Optional mask as bytes (PNG with transparency). When
                multiple images are provided, mask applies to the first image.
            markup_data: Optional markup layer as an RGBA PNG the size of the
                first image: drawn marks opaque, the rest transparent. Cannot
                be combined with mask_data.
            model: Image model (gpt-image-2 recommended)
            size: Output image size
            quality: Image quality (GPT Image models only)
            n: Number of images to generate
            complexity: auto (omitted), low, medium or high; dropped on models without it
            **kwargs: Additional parameters

        Returns:
            Dict with 'images' (list of base64 data) and metadata
        """
        return await asyncio.to_thread(
            self._edit_image_sync, image_data, prompt,
            mask_data=mask_data, model=model, size=size, quality=quality,
            moderation=moderation, n=n, background=background,
            input_fidelity=input_fidelity, output_format=output_format,
            output_compression=output_compression, complexity=complexity,
            markup_data=markup_data, **kwargs
        )
