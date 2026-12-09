<!-- ABOUTME: Help documentation for the OpenAI Vision ComfyUI node. -->
<!-- ABOUTME: Analyzes images using OpenAI vision models. -->

# OpenAI Vision

Analyzes images using OpenAI's vision capabilities. Supports multiple images in a batch and configurable detail levels, plus reasoning depth and verbosity for the gpt-6.x and gpt-5.6 models.

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| image | Image | — | Image(s) to analyze (ComfyUI tensor) |
| prompt | String | Describe this image in detail. | Question or instruction about the image(s) |
| client | OPENAI_API_CLIENT | — | OpenAI API client (optional if API key is in Settings) |
| model | Combo | gpt-6.2-sol | Vision model (optional). Options: gpt-6.2-sol, gpt-6.2-astra, gpt-6.1-sol, gpt-6.1-terra, gpt-6-astra, gpt-6-sol, gpt-6-luna, gpt-5.6-sol, gpt-5.6-terra, gpt-5.6-luna, chat-latest |
| detail | Combo | auto | Image detail level: auto, low (faster/cheaper), high (more detailed) or original (full resolution) (optional). On gpt-6-astra and the gpt-5.6 tiers, auto already behaves as original |
| max_tokens | Int | 4096 | Maximum analysis length (optional). Range: 256–128000 |
| temperature | Float | 0.4 | Creativity level, lower=more factual (optional). Range: 0.0–2.0. Sent only when `reasoning_effort` is `none` on gpt-6.1-terra, gpt-6-sol, gpt-6-luna or a gpt-5.6 tier; dropped otherwise, since every model rejects it while reasoning |
| reasoning_effort | Combo | default | Reasoning depth: default / none / minimal / low / medium / high / xhigh (optional). `default` sends nothing, so the model reasons at its own default (medium). `none` turns reasoning off on gpt-6.1-terra, gpt-6-sol, gpt-6-luna and the gpt-5.6 tiers; the gpt-6.2 tiers, gpt-6.1-sol and gpt-6-astra cannot turn it off, so there `none` acts like `default`. `minimal` is rejected by every current model and is sent as `low`. Dropped for chat-latest |
| verbosity | Combo | default | Output verbosity: default / low / medium / high (optional). Shapes how chatty the response is independent of max_tokens. Not sent to chat-latest, which accepts it but ignores it |
| seed | Int | -1 | Seed for reproducible outputs (best-effort). -1 randomizes every run (optional) |
| response_format | Combo | default | Output format: default, json_object (JSON mode) or json_schema (strict Structured Outputs, using the `json_schema` input) (optional) |
| json_schema | String | (empty) | JSON Schema the reply must match when response_format is json_schema, sent with `strict: true` (optional). Strict mode needs every property in `required` and `additionalProperties: false` on each object. Empty, invalid or non-object JSON is refused before the request |
| service_tier | Combo | auto | Processing tier: auto / fast / flex (optional). `auto` sends nothing, and the API serves the request on its `default` tier. `fast` answers sooner at a higher price; chat-latest accepts it but answers on the default tier, so the node refuses that pair. `flex` is slower and cheaper and can take minutes; it runs on gpt-6.1-sol, gpt-6.1-terra, gpt-6-astra, gpt-6-sol, gpt-6-luna and the gpt-5.6 tiers, and the gpt-6.2 tiers and chat-latest reject it. On a model that does not apply the chosen tier, the node stops before any request with an error naming the models that accept it. The node logs the tier the API reports; the gpt-5.6 tiers report a fast request as `priority` |

## Output

| Output | Type | Description |
|--------|------|-------------|
| analysis | String | Text analysis of the image(s) |

## Notes

- Supports batch images — all images in the tensor are sent together as a multi-image vision request
- Use "low" detail for faster/cheaper analysis, "high" for fine-grained detail
- The temperature default of 0.4 is sent only with `reasoning_effort` none on gpt-6.1-terra, gpt-6-sol, gpt-6-luna or a gpt-5.6 tier; every other case drops it
- `reasoning_effort` and `verbosity` apply to the gpt-6.x and gpt-5.6 models; chat-latest drops both
- Set response_format to json_schema and paste a schema into `json_schema` to get the analysis as JSON of a fixed shape, for example a list of objects with their colors. An image with a strict schema returned 200 on gpt-6.2-sol and gpt-6.1-sol (measured 2026-11-18)
- `gpt-6.2-sol` is the default vision model; both gpt-6.2 tiers took image input at every detail level (measured 2026-11-18). `gpt-6.2-astra` costs $8/$40 per MTok. `gpt-6.1-sol` also takes image input (measured 2026-10-01). `gpt-6.1-terra` also takes image input (measured 2026-11-03) at half Sol's price ($1/$5 per MTok). Use `gpt-6-astra` for the most demanding analysis ($10/$50 per MTok)
