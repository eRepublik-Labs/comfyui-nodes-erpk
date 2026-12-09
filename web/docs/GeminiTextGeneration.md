<!-- ABOUTME: Help documentation for the Gemini Text Generation ComfyUI node. -->
<!-- ABOUTME: Generates text using Gemini models with configurable sampling and output format. -->

# Gemini Text Generation

Generates text using Gemini models. Supports structured JSON output, thinking/reasoning modes, and configurable sampling parameters.

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| prompt | String | "" | Text prompt for Gemini |
| client | GEMINI_API_CLIENT | - | Gemini API client (optional if API key is configured in Settings) |
| model | Combo | gemini-4-hydrogen | Model to use: gemini-4-hydrogen, gemini-4-neon, gemini-4-carbon, gemini-4-argon (deprecated, served by 4 Carbon starting 2026-12-15), gemini-3.1-pro-preview, gemini-3.8-flash, gemini-3.7-flash (deprecated, served by 3.8 Flash), gemini-3.6-flash, gemini-3.5-flash (deprecated, served by 3.6 Flash), gemini-3.5-flash-lite (optional) |
| temperature | Float | 0.7 | Creativity level, 0.0=focused to 2.0=very creative Ignored by Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon (optional) |
| max_tokens | Int | 8192 | Maximum response length, 256-65536. Google recommends at least 32768 for Gemini 4 Argon and 4 Carbon, and 65536 for 4 Hydrogen. Thinking counts toward it, and a reply cut off at the limit raises an error rather than returning partial text (optional) |
| top_p | Float | 0.95 | Nucleus sampling threshold, 0.0=disabled. Ignored by Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon (optional) |
| top_k | Int | 40 | Top-k sampling limit, 0=disabled. Ignored by Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon (optional) |
| stop_sequences | String | "" | Stop generation at these sequences, one per line, max 5 (optional) |
| response_mime_type | Combo | default | Output format: default, text/plain, or application/json (optional) |
| response_schema | String | "" | JSON schema for structured output, used with application/json (optional) |
| thinking_level | Combo | none | Reasoning depth: none, minimal, low, medium, high, xhigh. none sends no setting, so the model thinks at its own default level (it does not turn thinking off). The node raises minimal to low on 4 Neon, 4 Carbon, 4 Hydrogen, 4 Argon, 3.1 Pro Preview, 3.7 Flash and 3.8 Flash, which reject it. Only 4 Hydrogen and 4 Neon take xhigh; every other model gets high (optional) |

## Output

| Output | Type | Description |
|--------|------|-------------|
| response | String | Generated text |

## Notes

- Set response_mime_type to "application/json" and provide a response_schema for structured data extraction
- Thinking levels increase output quality but use more tokens; only supported on Gemini 3+ models
- Set top_p to 0.0 or top_k to 0 to disable that sampling method
- Stop sequences are limited to 5 by the Gemini API
