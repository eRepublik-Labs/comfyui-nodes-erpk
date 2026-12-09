<!-- ABOUTME: Help documentation for the Gemini Image Generation ComfyUI node. -->
<!-- ABOUTME: Generates images from text descriptions using Gemini's image generation models. -->

# Gemini Image Generation

Generates images from text descriptions using Gemini's image generation models. Supports multiple aspect ratios, resolutions, and optional text descriptions.

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| prompt | String | "" | Description of the image to generate |
| client | GEMINI_API_CLIENT | - | Gemini API client (optional, uses API key from config) |
| model | Combo | gemini-nano-banana-3 | Image model: gemini-nano-banana-3, gemini-nano-banana-2.1, gemini-3.1-flash-image (deprecated in favour of Nano Banana 2.1), gemini-3.1-flash-lite-image, gemini-3-pro-image (optional) |
| temperature | Float | 1.0 | Creativity level, 0.0-2.0. The image models report a maximum of 1.0; higher values are accepted without error but have no documented effect (optional) |
| aspect_ratio | Combo | default | Image aspect ratio: default, 1:1, 1:4, 1:8, 2:3, 3:2, 3:4, 4:1, 4:3, 4:5, 5:4, 8:1, 9:16, 16:9, 21:9. Nano Banana 3, Nano Banana 2.1 and 3.1 Flash take all 14; 3.1 Flash Lite and 3 Pro have no 1:4, 4:1, 1:8 or 8:1 and use the closest supported ratio (optional) |
| image_size | Combo | default | Resolution: default, 0.5K, 1K, 2K, 4K, 8K. Nano Banana 3 takes 1K-8K, 3.1 Flash 0.5K-4K, Nano Banana 2.1 and 3 Pro 1K-4K, 3.1 Flash Lite 1K only. A size above the model's largest uses its largest (8K on Nano Banana 2.1 sends 4K); 0.5K on a model without it uses its smallest. One 8K image bills about $0.34 (optional) |
| response_modalities | Combo | IMAGE | IMAGE (image only) or TEXT+IMAGE (image + text description) (optional) |
| enable_google_search | Boolean | false | Enable Google Search grounding on Nano Banana 3, Nano Banana 2.1, 3.1 Flash and 3 Pro; ignored on 3.1 Flash Lite, which does not support it (optional) |
| background | Combo | default | default sends nothing. transparent asks Nano Banana 3 for a PNG with an alpha channel; the `mask` output holds 1 - alpha. Any other model raises before the request (optional) |
| thinking | Combo | default | Thinking level: default, minimal, medium, high. default sends none, so the model thinks at its own level. Nano Banana 3 takes minimal, medium and high; Nano Banana 2.1, 3.1 Flash and 3.1 Flash Lite take high; 3 Pro has no measured level, so it takes none. Any other choice raises before the request and names the models that accept the level (optional) |

## Output

| Output | Type | Description |
|--------|------|-------------|
| image | IMAGE | Generated image tensor |
| description | String | Text description (only populated when response_modalities is TEXT+IMAGE) |
| mask | MASK | 1 - alpha of the image, as LoadImage builds it. All zeros, at the image's height and width, for an opaque image |

## Notes

- Nano Banana 3 (the default) supports all 14 aspect ratios and 1K to 8K; it has no 0.5K tier, so the node raises 0.5K to 1K. Without an aspect_ratio it picks one: a still-life prompt came back 4:3 (1152x864 at 1K, 9344x7008 at 8K)
- Nano Banana 3 calls get at least a 15-minute timeout, as Google asks for 4K and 8K at high thinking. An image call that times out is not sent again, because Google may already have billed it. One 8K call took 23 s (measured 2026-12-09)
- Transparent errors read `background 'transparent' is not supported by gemini-nano-banana-2.1; models that accept it: gemini-nano-banana-3`; thinking errors name the level and the models that take it
- Nano Banana 2.1 supports all 14 aspect ratios and 1K to 4K; it has no 0.5K tier, so the node raises 0.5K to 1K and 8K to 4K
- 3.1 Flash supports all 14 aspect ratios and resolutions from 0.5K to 4K
- 3 Pro supports resolutions from 1K to 4K and 10 aspect ratios (no 1:4, 4:1, 1:8, 8:1)
- 3.1 Flash Lite outputs 1K only, has 10 aspect ratios (no 1:4, 4:1, 1:8, 8:1) and no Google Search grounding
- API key resolved from ComfyUI Settings or config.ini — connect a `client` from Gemini API Config only when you need shared safety/system-instruction state across nodes
