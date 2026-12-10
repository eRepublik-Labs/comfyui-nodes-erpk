# WaveSpeed AI - ComfyUI Custom Nodes

**Version:** 2026.11.8 (CalVer)
**Category:** ERPK/WaveSpeedAI
**Namespace:** ERPK Organization Custom Nodes

Part of the [ERPK Custom Nodes Collection](../../README.md) for ComfyUI.

---

## ByteDance Seedream V4 Nodes
![ByteDance Nodes Preview](assets/bytedance-preview.png)

## Qwen Image Nodes
![Qwen Nodes Preview](assets/qwen-preview.png)

ComfyUI custom nodes for WaveSpeed AI integration. Covers image generation (ByteDance Seedream V4/V4.5/V5.0 Lite, Qwen Image family, Qwen Image 2.0 and 3.0, Dreamina, JibMix, MiniMax H3) and video generation (Bytedance Seedance 2.0 and 2.5, Alibaba WAN 2.7, Kling 2.5 Turbo / 2.6 / 3.0 / O3 with Kling Elements, Lightricks LTX 2 Pro, WaveSpeed LTX 2.3, MiniMax H3).

## Features

### ByteDance Seedream V4 Models

| Node | Description | Dimensions | Input Images | Output | Pricing | API Docs |
|------|-------------|------------|--------------|--------|---------|----------|
| **Seedream V4** | Text-to-image generation | 320-4096px (step 8)<br>Default: 1408×1408 | N/A | Single image | Standard | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4) |
| **Seedream V4 Sequential** | Multi-image generation with cross-image consistency | 320-4096px (step 8)<br>Default: 1408×1408 | N/A | 1-15 images | $0.027/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-sequential) |
| **Seedream V4 Edit** | Image-to-image editing | 320-4096px (step 8) | Up to 10, IMAGE batch or URLs | Single image | Standard | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-edit) |
| **Seedream V4 Edit Sequential** | Multi-image editing with coherent results | 320-4096px (step 8) | Up to 10, IMAGE batch or URLs (optional) | 1-15 images | $0.027/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-edit-sequential) |

### ByteDance Seedream V4.5 Models

Enhanced typography and text rendering for posters, logos, UI, and marketing layouts.

| Node | Description | Dimensions | Input Images | Output | Pricing | API Docs |
|------|-------------|------------|--------------|--------|---------|----------|
| **Seedream V4.5** | Text-to-image with enhanced typography | 1024-4096px (step 8)<br>Default: 2048×2048 | N/A | Single image | Standard | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-5) |
| **Seedream V4.5 Sequential** | Multi-image generation with typography | 1024-4096px (step 8)<br>Default: 2048×2048 | N/A | 1-15 images | $0.027/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-5-sequential) |
| **Seedream V4.5 Edit** | Image editing with enhanced typography | 1024-4096px (step 8) | Up to 10, IMAGE batch or URLs | Single image | Standard | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-5-edit) |
| **Seedream V4.5 Edit Sequential** | Multi-image editing with typography | 1024-4096px (step 8) | Up to 10, IMAGE batch or URLs (optional) | 1-15 images | $0.027/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-5-edit-sequential) |

### ByteDance Seedream V5.0 Lite Models

Same capabilities as V4.5 with higher minimum resolution (1440px) at a lower price point.

| Node | Description | Dimensions | Input Images | Output | Pricing | API Docs |
|------|-------------|------------|--------------|--------|---------|----------|
| **Seedream V5.0 Lite** | Text-to-image with higher minimum resolution | 1440-4096px (step 8)<br>Default: 2048x2048 | N/A | Single image | $0.035/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite) |
| **Seedream V5.0 Lite Sequential** | Multi-image generation at higher resolution | 1440-4096px (step 8)<br>Default: 2048x2048 | N/A | 1-15 images | $0.035/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite-sequential) |
| **Seedream V5.0 Lite Edit** | Image editing at higher resolution | 1440-4096px (step 8) | Up to 10, IMAGE batch or URLs | Single image | $0.035/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite-edit) |
| **Seedream V5.0 Lite Edit Sequential** | Multi-image editing at higher resolution | 1440-4096px (step 8) | Up to 10, IMAGE batch or URLs (optional) | 1-15 images | $0.035/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite-edit-sequential) |

### ByteDance Seedream V5.0 Pro Models

Sized by an aspect ratio (15 options) plus a 1k/1.5k/2k resolution tier instead of width and height. The endpoints take no seed. Both image nodes offer jpeg or png output and a standard or fast prompt rewrite.

| Node | Description | Size | Input Images | Output | Pricing | API Docs |
|------|-------------|------|--------------|--------|---------|----------|
| **Seedream V5.0 Pro** | Text-to-image | Aspect ratio + 1k/1.5k/2k | N/A | Single image | $0.045 (1k, 1.5k), $0.09 (2k) | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5.0-pro) |
| **Seedream V5.0 Pro Edit** | Image editing; aspect ratio can follow the first image | Aspect ratio or auto + 1k/1.5k/2k | Up to 10, IMAGE batch or URLs | Single image | As above, +$0.003 per extra input image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5.0-pro-edit) |
| **Seedream V5.0 Pro Layers** | Splits an image into a clean base plus one layer and mask per object | 1k/1.5k/2k | Exactly 1, IMAGE or URL | Base image + layer and mask lists | $0.765 (1k, 1.5k), $1.53 (2k) | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5.0-pro-layer-decomposition) |

Pro Layers outputs its layers and masks as lists rather than batches, because each layer comes back cropped to its object at its own size. No positions are returned, so layers cannot be placed back on the base automatically.

### ByteDance Seedream V5.5 Models

Sized by an aspect ratio (15 options) plus a 1k/1.5k/2k resolution tier. The endpoints take no seed, so the seed input only controls ComfyUI's cache. The image and edit nodes default to png, offer an auto, transparent or opaque background, and output the result's alpha as a `mask` (1 where opaque).

| Node | Description | Size | Input Images | Output | Pricing | API Docs |
|------|-------------|------|--------------|--------|---------|----------|
| **Seedream V5.5** | Text-to-image with optional transparent background | Aspect ratio + 1k/1.5k/2k | N/A | Image + mask | $0.02 (1k, 1.5k), $0.035 (2k) | [Link](https://wavespeed.ai/docs/docs-api/bytedance/seedream-v5.5) |
| **Seedream V5.5 Edit** | Image editing; aspect ratio can follow the first image | Aspect ratio or auto + 1k/1.5k/2k | Up to 10, IMAGE batch, grid or URLs | Image + mask | As above, +$0.008 for every input image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/seedream-v5.5/edit) |
| **Seedream V5.5 Layers** | Splits an image into a clean base plus one layer and mask per object | 1k/1.5k/2k | Exactly 1, IMAGE or URL | Base image + layer and mask lists | `max_images` x $0.02 (1k, 1.5k) or x $0.035 (2k), billed even when fewer images return. Default 10 images is $0.20 at 1k | [Link](https://wavespeed.ai/docs/docs-api/bytedance/seedream-v5.5/layer-decomposition) |

### ByteDance Seedream V5.0 Flash Models

Sized by an aspect ratio (15 options) plus a 1k/1.5k/2k resolution tier, at one flat price for every tier. The endpoints take no seed, so the seed input only controls ComfyUI's cache.

| Node | Description | Size | Input Images | Output | Pricing | API Docs |
|------|-------------|------|--------------|--------|---------|----------|
| **Seedream V5.0 Flash** | Text-to-image | Aspect ratio + 1k/1.5k/2k | N/A | Single image | $0.027/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/seedream-v5.0-flash) |
| **Seedream V5.0 Flash Edit** | Image editing; aspect ratio can follow the first image | Aspect ratio or auto + 1k/1.5k/2k | Up to 10, IMAGE batch, grid or URLs | Single image | $0.027/image, however many images go in | [Link](https://wavespeed.ai/docs/docs-api/bytedance/seedream-v5.0-flash/edit) |
| **Seedream V5.0 Flash Layers** | Splits an image into a clean base plus up to 16 layers with masks | 1k/1.5k/2k | Exactly 1, IMAGE or URL | Base image + layer and mask lists | $0.459/run | [Link](https://wavespeed.ai/docs/docs-api/bytedance/seedream-v5.0-flash/layer-decomposition) |

### FLUX.2 Pro Models

Sized by width and height. The endpoints take a seed, and -1 picks a random one.

| Node | Description | Dimensions | Input Images | Output | Pricing | API Docs |
|------|-------------|------------|--------------|--------|---------|----------|
| **FLUX.2 Pro** | Text-to-image | 256-2048px (step 16)<br>Default: 1024x1024 | N/A | Single image | $0.03/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/flux-2-pro-text-to-image) |
| **FLUX.2 Pro Edit** | Image editing; width and height at 0 let the API choose the size | 256-2048px, or 0x0 | Up to 3, IMAGE batch, grid or URLs | Single image | $0.06/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/flux-2-pro-edit) |

### Qwen Image Models

| Node | Models | Description | Dimensions | Input Images | Language | Output | Pricing | API Docs |
|------|--------|-------------|------------|--------------|----------|--------|---------|----------|
| **Qwen Image 2.0 Text-to-Image** | Qwen Image 2.0,<br>Qwen Image 2.0 Pro | Next-gen Qwen image generation (full replacement for Qwen 1.x) | 256-2048px (step 8)<br>Default: 1024×1024 | N/A | 🇨🇳 🇬🇧 | Single image | Standard / Pro pricing | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-2.0/text-to-image) |
| **Qwen Image 2.0 Edit** | Qwen Image 2.0,<br>Qwen Image 2.0 Pro | Next-gen Qwen image editing | 256-1536px (step 8) | Up to 3, IMAGE batch or URLs | 🇨🇳 🇬🇧 | Single image | Standard / Pro pricing | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-2.0/edit) |
| **Qwen Image 3.0 Text-to-Image** | Qwen Image 3.0,<br>Qwen Image 3.0 Pro | Qwen Image 3.0 generation, optional prompt expansion | 1k or 2k, 15 aspect ratios<br>Default: 1k, 1:1 | N/A | 🇨🇳 🇬🇧 | Single image | 3.0: $0.03; Pro: $0.04 (1k), $0.075 (2k) | [Link](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-qwen-image-3.0-text-to-image) |
| **Qwen Image 3.0 Edit** | Qwen Image 3.0,<br>Qwen Image 3.0 Pro | Qwen Image 3.0 editing, optional prompt expansion | 1k or 2k, 15 aspect ratios or auto (first image) | 1-3 required, IMAGE batch or URLs, 384-2048px per side | 🇨🇳 🇬🇧 | Single image | 3.0: $0.03; Pro: $0.04 (1k), $0.075 (2k); +$0.003 per input image | [Link](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-qwen-image-3.0-edit) |
| **Qwen Image Text-to-Image** | Qwen Image (20B MMDiT),<br>Qwen Image 2512 (7B) | Bilingual text-to-image generation | 256-1536px (step 8)<br>Default: 1024×1024 | N/A | 🇨🇳 🇬🇧 | Single image<br>~5-8 sec | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-text-to-image) |
| **Qwen Image Edit** | Qwen Edit | Low-level & high-level semantic editing | 256-1536px (step 8) | 1 required, IMAGE or URL | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit) |
| **Qwen Image Edit Plus** | Qwen Edit Plus,<br>Qwen Edit 2511 | Advanced multi-image context editing | 256-1536px (step 8) | Up to 3 required, IMAGE batch or URLs | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-plus) |
| **Qwen Image Multiple Angles** | Qwen Edit 2509 | Angle-based image transformation | 256-1536px (step 8)<br>Default: 1024×1024 | 1-3 required, IMAGE batch or URLs | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-2509-multiple-angles) |
| **Qwen Image Multiple Angles (96 poses)** | Qwen Image Edit Multiple Angles | Re-renders a subject from one of 96 camera poses (8 azimuths, 4 elevations, 3 framings) | Follows the API default | 1-3 required, IMAGE batch or URLs | 🇨🇳 🇬🇧 | Single image | $0.025/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-multiple-angles) |
| **Qwen Image LoRA** | Qwen Image,<br>Qwen Image 2512 | Text-to-image with LoRA model influences | 256-1536px (step 8)<br>Default: 1024×1024 | N/A | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-text-to-image-lora) |
| **Qwen Image Edit LoRA** | Qwen Edit LoRA | Single-image editing with LoRA influences | 256-1536px (step 8)<br>Default: 1024×1024 | 1 required, IMAGE or URL | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-lora) |
| **Qwen Image Edit Plus LoRA** | Qwen Edit Plus LoRA,<br>Qwen Edit 2511 LoRA | Multi-image editing with LoRA influences | 256-1536px (step 8)<br>Default: 1024×1024 | Up to 3 required, IMAGE batch or URLs | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-plus-lora) |
| **Qwen Image Layered** | Qwen Layered | Image decomposition into RGBA layers | N/A | 1 required, IMAGE or URL | 🇨🇳 🇬🇧 | 2-8 RGBA layers | $0.025/layer | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-layered) |
| **Qwen Image Max** | Qwen Image Max | Premium 20B text-to-image generation | 256-1536px (step 8)<br>Default: 1024x1024 | N/A | 🇨🇳 🇬🇧 | Single image | $0.07/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-max-text-to-image) |
| **Qwen Image Max Edit** | Qwen Image Max | Premium 20B multi-reference editing | 256-1536px (step 8) | Up to 3 required, IMAGE batch or URLs | 🇨🇳 🇬🇧 | Single image | $0.07/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-max-edit) |
| **JibMix Qwen Image** | JibMix Qwen | Portrait-optimized text-to-image | 256-1536px (step 8)<br>Default: 1024x1024 | N/A | 🇨🇳 🇬🇧 | Single image | $0.02/image | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/jib-mix-qwen-image-text-to-image) |

### MiniMax H3 Image Models

| Node | Description | Resolution | Input Images | Pricing | API Docs |
|------|-------------|------------|--------------|---------|----------|
| **MiniMax H3 Text-to-Image** | Single image in one of 15 aspect ratios; connect a LoRA Stack for the -lora endpoint | 1k (~1MP) / 2k (~4MP) | N/A | $0.02 (1k) / $0.06 (2k); +$0.015 with LoRAs | [Link](https://wavespeed.ai/models/wavespeed-ai/minimax-h3/text-to-image) |
| **MiniMax H3 Image Edit** | Re-render a subject from reference images into a new scene, outfit or style, preserving identity; cite references as `<Picture N>` | 1k / 2k | 1-9 (IMAGE batch or URLs) | $0.03 (1k) / $0.09 (2k); +$0.005 per extra reference; +$0.015 with LoRAs | [Link](https://wavespeed.ai/models/wavespeed-ai/minimax-h3/image-edit) |
| **MiniMax H3 LoRA Stack** | Config node: up to 3 `{path, scale}` LoRA weights. Connect to the Text-to-Image or Image Edit `loras` socket | - | - | Free (no API call) | - |

### ByteDance Dreamina Models

| Node | Models | Description | Dimensions | Input Images | Output | Pricing | API Docs |
|------|--------|-------------|------------|--------------|--------|---------|----------|
| **Dreamina Text-to-Image** | Dreamina V3.0,<br>Dreamina V3.1 | Text-to-image with optional prompt expansion | 512-2048px (step 8)<br>Default: 1328×1328 | N/A | Single image | $0.027/image | [V3.0](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-dreamina-v3-text-to-image) / [V3.1](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-dreamina-v3-1-text-to-image) |
| **Dreamina Edit** | Dreamina V3.0 | Single-image editing | 512-2048px (step 8)<br>Default: 1328×1328 | 1 required | Single image | $0.027/image | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-dreamina-v3-edit) |

### Video Generation Models

Video nodes return a STRING URL (pipe to `WaveSpeed Preview Video` or the Preview Anything utility node). Long-running polling: 10s interval, timing out after 15 minutes on most nodes, 20 on MiniMax H3 Reference-to-Video and 30 on the Seedance 2.5 family and MiniMax H3 Video Edit.

| Node | Models / Tiers | Description | Duration | Aspect / Resolution | API Docs |
|------|----------------|-------------|----------|---------------------|----------|
| **Bytedance Seedance 2.0 Text-to-Video** | Seedance 2.0, Turbo, Fast, Fast Turbo | Native audio-visual generation; up to 4 reference images / videos / audios (IMAGE batch input and audio from Load Audio also accepted; audio needs an image or video reference beside it) | 4-15s | 16:9/9:16/4:3/3:4/1:1/21:9 · 480p/720p/1080p (Turbo variants: 720p/1080p only) | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedance-2.0-text-to-video) |
| **Bytedance Seedance 2.0 Image-to-Video** | Seedance 2.0, Turbo, Fast, Fast Turbo | Animate source image with audio; optional end frame. Accepts IMAGE tensor inputs (encoded as base64 data URIs) or URL strings | 4-15s | Same as T2V | [Link](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedance-2.0-image-to-video) |
| **Bytedance Seedance 2.5 Text-to-Video** | Seedance 2.5, Turbo | Longer clips and 4k; up to 4 reference images / videos / audios (IMAGE batch input and audio from Load Audio also accepted) | 4-30s | 16:9/9:16/4:3/3:4/1:1/21:9 · 480p/720p/1080p/4k | [Link](https://wavespeed.ai/models/bytedance/seedance-2.5/text-to-video) |
| **Bytedance Seedance 2.5 Image-to-Video** | Seedance 2.5, Turbo, Spicy | Animate source image with audio; optional ending frame. Accepts IMAGE tensor inputs or URL strings. Aspect ratio follows the input image | 4-30s | 480p/720p/1080p/4k | [Link](https://wavespeed.ai/models/bytedance/seedance-2.5/image-to-video) |
| **Bytedance Seedance 2.5 Video Edit** | Seedance 2.5, Turbo | Rewrite an existing clip from a prompt; chains off any node's video_url. Reference audio as URLs or straight from Load Audio. Duration follows the input | follows input | 480p/720p/1080p/4k | [Link](https://wavespeed.ai/models/bytedance/seedance-2.5/video-edit) |
| **Bytedance Seedance 2.5 Video Extend** | Seedance 2.5 | Continue a clip past its final frame, reading up to 30s as context; chains off any node's video_url | 4-30s new segment | 480p/720p/1080p/4k | [Link](https://wavespeed.ai/models/bytedance/seedance-2.5/video-extend) |
| **MiniMax H3 Text-to-Video** | MiniMax H3 (MiniMax-hosted) | Picture and native stereo audio in one pass; audio steered by an `Audio:` line in the prompt. No API seed | 4-15s | 16:9/9:16/1:1/4:3/3:4/21:9 · 768p/2k | [Link](https://wavespeed.ai/models/minimax/h3/text-to-video) |
| **MiniMax H3 Image-to-Video** | MiniMax H3 (MiniMax-hosted) | Animate a first frame, optionally interpolating toward a last frame. Canvas follows the first image. No API seed | 4-15s | 768p/2k | [Link](https://wavespeed.ai/models/minimax/h3/image-to-video) |
| **MiniMax H3 Reference-to-Video** | MiniMax H3 (MiniMax-hosted) | Up to 9 reference images, 3 videos, 3 audios, each cited in the prompt by `<Picture N>` / `<Video N>` / `<Audio N>` tags. Accepts IMAGE, VIDEO and AUDIO inputs directly, or URLs. No API seed | 4-15s | 16:9/9:16/1:1/4:3/3:4/21:9 · 768p/2k | [Link](https://wavespeed.ai/models/minimax/h3/reference-to-video) |
| **MiniMax H3 Video Edit** | MiniMax H3 (open weights) | Rewrite lighting, style, environment or elements of a clip; up to 9 reference images and 3 audios; takes a VIDEO input or chains off any node's video_url. Duration and aspect follow the input unless set | follows input or 3-15s | 480p/540p/768p/1080p | [Link](https://wavespeed.ai/models/wavespeed-ai/minimax-h3/video-edit) |
| **MiniMax H3 Video Extend** | MiniMax H3 (open weights) | Append a new segment after a clip's last frame, optionally toward a target end frame; takes a VIDEO input or chains off any node's video_url | 3-15s new segment | 480p/540p/768p/1080p | [Link](https://wavespeed.ai/models/wavespeed-ai/minimax-h3/video-extend) |
| **Alibaba WAN 2.7 Text-to-Video** | WAN 2.7 | Long-form video from text | 2-15s | 16:9/9:16/1:1 · 720p/1080p | [Link](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-wan-2.7-text-to-video) |
| **Alibaba WAN 2.7 Image-to-Video** | WAN 2.7 | Animate a source image, optional end frame; frames as IMAGE inputs or URLs | 2-15s | Same as T2V | [Link](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-wan-2.7-image-to-video) |
| **Alibaba WAN 2.7 Video Extend** | WAN 2.7 | Continue an existing clip | Configurable | Same as T2V | [Link](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-wan-2.7-video-extend) |
| **Kling Elements** | Kling Elements | Create a reusable element ID (character/style/scene anchor) for Pro-variant `element_list` inputs | N/A | N/A | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-elements) |
| **Kling 2.5 Turbo Text-to-Video** | Kling 2.5 Turbo Pro | T2V; Std tier is not exposed for this modality | 5s/10s | 16:9/9:16/1:1 | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-v2.5-turbo-pro-text-to-video) |
| **Kling 2.5 Turbo Image-to-Video** | Kling 2.5 Turbo Std, Pro | I2V; Pro adds `last_image` for keyframe interpolation | 5s/10s | Inferred from image | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-v2.5-turbo-std-image-to-video) |
| **Kling 2.6 Text-to-Video** | Kling 2.6 Std, Pro | T2V; Pro adds `cfg_scale` and `sound` (joint audio-video) | 5s/10s | 16:9/9:16/1:1 | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-v2.6-std-text-to-video) |
| **Kling 2.6 Image-to-Video** | Kling 2.6 Std, Pro | I2V; Pro adds `cfg_scale`, `end_image`, and `sound` (end_image and sound are mutually exclusive) | 5s/10s | Inferred from image | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-v2.6-std-image-to-video) |
| **Kling 3.0 Text-to-Video** | Kling 3.0 Std, Pro, 4K | T2V with negative_prompt, cfg_scale, sound, shot_type, multi_prompt, element_list | 3-15s | 16:9/9:16/1:1 | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-v3.0-std-text-to-video) |
| **Kling 3.0 Image-to-Video** | Kling 3.0 Std, Pro, 4K | I2V with negative_prompt, end_image, cfg_scale, sound, shot_type, multi_prompt, element_list | 3-15s | Inferred from image | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-v3.0-std-image-to-video) |
| **Kling O3 Text-to-Video** | Kling O3 Std, Pro | T2V; Pro adds `element_list` for visual consistency | 3-15s (Std) / 5s/10s (Pro) | 16:9/9:16/1:1 | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-video-o3-std-text-to-video) |
| **Kling O3 Image-to-Video** | Kling O3 Std, Pro | I2V with end_image, sound, shot_type, multi_prompt; Pro adds `element_list` | 3-15s (Std) / 5s/10s (Pro) | Inferred from image | [Link](https://wavespeed.ai/docs/docs-api/kwaivgi/kling-video-o3-std-image-to-video) |
| **Lightricks LTX 2 Pro Text-to-Video** | LTX 2 Pro | Short-form video with optional audio | 6/8/10s | Default | [Link](https://wavespeed.ai/docs/docs-api/lightricks/lightricks-ltx-2-pro-text-to-video) |
| **Lightricks LTX 2 Pro Image-to-Video** | LTX 2 Pro | Animate image with optional audio | 6/8/10s | Inferred from image | [Link](https://wavespeed.ai/docs/docs-api/lightricks/lightricks-ltx-2-pro-image-to-video) |
| **WaveSpeed LTX 2.3 Text-to-Video** | LTX 2.3 | Longer silent clips with seed control | 5-20s | 16:9/9:16 · 480p/720p/1080p | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/ltx-2.3-text-to-video) |
| **WaveSpeed LTX 2.3 Image-to-Video** | LTX 2.3 | Animate source image | 5-20s | 480p/720p/1080p · aspect inferred | [Link](https://wavespeed.ai/docs/docs-api/wavespeed-ai/ltx-2.3-image-to-video) |

**LTX note:** LTX 2.3 and LTX 2 Pro are separate nodes (not a unified dropdown) — LTX 2 Pro has `generate_audio`, LTX 2.3 has `resolution`/`aspect_ratio`/`seed`. The APIs take different parameter sets.

**Kling namespace note:** Kling 2.5 Turbo lives under `kling-v2.5-turbo-{std,pro}-*`, Kling 2.6 under `kling-v2.6-{std,pro}-*`, Kling 3.0 under `kling-v3.0-{std,pro,4k}-*`, and Kling O3 under `kling-video-o3-{std,pro}-*`. Despite the shared "Kling" brand they're separate model families with separate API namespaces.

**Kling Elements:** the `Kling Elements` node returns an element ID — pass it through the `element_list` JSON array of Pro-variant Kling i2v/t2v nodes (V3 Std/Pro/4K, O3 Pro) to lock characters/styles across generations.

**Kling i2v IMAGE inputs:** all Kling i2v nodes (V2.5 Turbo, V2.6, V3, O3) and the Kling Elements node accept a ComfyUI IMAGE tensor (encoded as a base64 data URI) on the `image` / `end_image` / `last_image` / `element_refer_images` inputs *or* a URL string on the matching `*_url` field. When both are provided, the IMAGE input takes precedence.

**Common Features (All Seedream Nodes):**
- Size preset dropdown with recommended resolutions
- Custom width/height with auto-sync from presets
- Aspect ratio display in node title (toggleable)
- Sync mode (wait for completion)
- Base64 output option

**Common Features (All Qwen Nodes):**
- Model variant selector (where applicable) for choosing between model versions
- Seed control for reproducibility
- Multiple output formats (jpeg, png, webp)
- Sync mode (wait for completion)
- Base64 output option

## Installation

### Prerequisites

**✅ Standalone Implementation:** This package is completely self-contained and does NOT require the official WaveSpeed AI ComfyUI nodes. All necessary API client functionality is included.

**🔧 Node Name Compatibility:** All custom nodes use unique node IDs to avoid conflicts with the official WaveSpeed ComfyUI nodes if both are installed.

### Manual Installation

1. Clone the repository to your ComfyUI custom nodes directory:

```bash
# Navigate to your ComfyUI custom_nodes directory
cd /path/to/ComfyUI/custom_nodes/

# Clone the repository as 'erpk'
git clone https://github.com/eRepublik-Labs/comfyui-nodes-erpk.git erpk
```

**Example installation path:**
```
/path/to/ComfyUI/custom_nodes/erpk/wavespeed/
```

2. Install the required dependencies:

```bash
cd erpk
pip install -r wavespeed/requirements.txt
```

The directory structure should look like:
```
ComfyUI/
  custom_nodes/
    erpk/
      wavespeed/
        __init__.py
        nodes.py
        requirements.txt
        config.ini (optional)
        seedream_v4.py
        seedream_v4_sequential.py
        seedream_v4_edit.py
        seedream_v4_edit_sequential.py
        seedream_v4_5.py
        seedream_v4_5_sequential.py
        seedream_v4_5_edit.py
        seedream_v4_5_edit_sequential.py
        qwen_image_text_to_image.py
        qwen_image_edit.py
        qwen_image_edit_plus.py
        qwen_image_multiple_angles.py
        qwen_image_lora.py
        qwen_image_edit_lora.py
        qwen_image_edit_plus_lora.py
        qwen_image_layered.py
        seedream_v5_lite.py
        seedream_v5_lite_sequential.py
        seedream_v5_lite_edit.py
        seedream_v5_lite_edit_sequential.py
        qwen_image_max.py
        qwen_image_max_edit.py
        jibmix_qwen_image.py
        dreamina_text_to_image.py
        dreamina_edit.py
        wavespeed_api/
          __init__.py
          client.py
          utils.py
          requests/
            seedream_v4.py
            seedream_v4_sequential.py
            seedream_v4_edit.py
            seedream_v4_edit_sequential.py
            seedream_v4_5.py
            seedream_v4_5_sequential.py
            seedream_v4_5_edit.py
            seedream_v4_5_edit_sequential.py
            qwen_image_text_to_image.py
            qwen_image_text_to_image_2512.py
            qwen_image_edit.py
            qwen_image_edit_plus.py
            qwen_image_edit_2511.py
            qwen_image_multiple_angles.py
            qwen_image_lora.py
            qwen_image_edit_lora.py
            qwen_image_edit_plus_lora.py
            qwen_image_edit_2511_lora.py
            qwen_image_text_to_image_2512_lora.py
            qwen_image_layered.py
            seedream_v5_lite.py
            seedream_v5_lite_sequential.py
            seedream_v5_lite_edit.py
            seedream_v5_lite_edit_sequential.py
            qwen_image_max.py
            qwen_image_max_edit.py
            jibmix_qwen_image.py
            dreamina_v3_text_to_image.py
            dreamina_v3_1_text_to_image.py
            dreamina_v3_edit.py
      web/
        aspect_ratio.js
```

### Requirements

- ComfyUI installation
- WaveSpeed AI API key
- Python dependencies:
  - `pydantic`
  - `requests` (or similar HTTP client)

## Usage

### Core Nodes

#### WaveSpeedAI Client Node
Optional if API key is configured via ComfyUI Settings or config.ini — WaveSpeed model nodes can run standalone.

1. Add the "WaveSpeedAI Client" node to your workflow
2. Enter your WaveSpeed AI API key (or leave empty to use Settings/config.ini)
3. Connect the client output to any WaveSpeed AI node

#### Upload Image Node
- Use to upload images to WaveSpeed AI for editing workflows
- Returns temporary URLs that expire after a short time

#### Preview/Save Nodes
- **Preview Video**: Download and preview generated videos
- **Save Audio**: Download and save generated audio files

### Bytedance Seedream V4 Node

1. Add the "WaveSpeedAI Bytedance Seedream V4" node to your workflow
2. Connect your WaveSpeed AI API client
3. Enter your text prompt
4. Configure width and height (optional)
5. Execute the workflow to generate images

### Bytedance Seedream V4 Edit Node

1. Add the "WaveSpeedAI Bytedance Seedream V4 Edit" node to your workflow
2. Connect your WaveSpeed AI API client
3. Provide up to 10 images: connect an IMAGE batch to `images`, or enter URLs in `image_url`, one per line or comma separated. A connected batch wins. More than 10 is an error, never a silent cut
4. Enter your editing prompt
5. Configure dimensions and options
6. Execute the workflow to edit images

### Bytedance Seedream V4 Sequential Node

1. Add the "WaveSpeedAI Bytedance Seedream V4 Sequential" node to your workflow
2. Connect your WaveSpeed AI API client
3. Enter your text prompt (e.g., "a sunset over mountains")
4. Set `max_images` to the number of images you want (1-15)
5. Configure dimensions and options (optional)
6. Execute the workflow to generate multiple coherent images

**Note:** The node automatically appends "Generate a set of {max_images} consecutive." to your prompt to ensure API compliance.

### Bytedance Seedream V4 Edit Sequential Node

1. Add the "WaveSpeedAI Bytedance Seedream V4 Edit Sequential" node to your workflow
2. Connect your WaveSpeed AI API client
3. Enter your editing prompt (e.g., "make the sky more vibrant")
4. Set `max_images` to the number of images you want (1-15)
5. Optionally provide reference images (up to 10)
6. Configure dimensions and options (optional)
7. Execute the workflow to generate multiple coherent edited images

**Note:** The node automatically appends "Generate a set of {max_images} consecutive." to your prompt to ensure API compliance.

### Qwen Image Text-to-Image Node

1. Add the "WaveSpeedAI Qwen Image Text-to-Image" node to your workflow
2. Select the model variant: **Qwen Image** (20B MMDiT) or **Qwen Image 2512** (7B, better text rendering)
3. Connect your WaveSpeed AI API client
4. Enter your text prompt (supports Chinese and English)
5. Configure dimensions (optional, default 1024x1024)
6. Set seed, output format, and other options (optional)
7. Execute the workflow to generate images

### Qwen Image Edit Node

1. Add the "WaveSpeedAI Qwen Image Edit" node to your workflow
2. Connect your WaveSpeed AI API client
3. Provide a single image to edit (URL or path)
4. Enter your editing prompt (supports Chinese and English)
5. Configure dimensions and options (optional)
6. Execute the workflow to edit the image

### Qwen Image Edit Plus Node

1. Add the "WaveSpeedAI Qwen Image Edit Plus" node to your workflow
2. Select the model variant: **Qwen Edit Plus** or **Qwen Edit 2511** (multi-person editing, improved consistency)
3. Connect your WaveSpeed AI API client
4. Provide up to 3 reference images (comma-separated URLs or paths)
5. Enter your editing prompt (supports Chinese and English)
6. Configure dimensions and options (optional)
7. Execute the workflow to generate edited images

### Qwen Image Multiple Angles Node

1. Add the "WaveSpeedAI Qwen Image Multiple Angles" node to your workflow
2. Connect your WaveSpeed AI API client
3. Provide 1-3 reference images (comma-separated URLs or paths)
4. Adjust angle parameters: horizontal (-90 to 90), vertical (-30 to 60), distance (0 close-up, 1 medium, 2 wide; fractions round to the nearest)
5. Optionally enter a text prompt to guide the transformation
6. Configure dimensions and options (optional)
7. Execute the workflow to generate angle-adjusted images

### Qwen Image Multiple Angles (96 poses) Node

1. Add the "Qwen Image Multiple Angles (96 poses)" node to your workflow
2. Connect 1-3 images to `reference_images`, or enter URLs in `reference_images_url`
3. Pick a camera pose: azimuth (8 positions around the subject), elevation (low, eye level, elevated, high) and framing (close-up, medium, wide)
4. Optionally enter a prompt; it is appended to the camera-angle prompt
5. Execute the workflow

### Qwen Image LoRA Node

1. Add the "WaveSpeedAI Qwen Image LoRA" node to your workflow
2. Select the model variant: **Qwen Image** (20B MMDiT) or **Qwen Image 2512** (7B, better text rendering)
3. Connect your WaveSpeed AI API client
4. Enter your text prompt (supports Chinese and English)
5. Provide the URL to your first LoRA model file and set its scale (0.0 to 4.0)
6. Optionally add up to 2 more LoRA models with individual scale settings
7. Configure dimensions and options (optional)
8. Execute the workflow to generate LoRA-guided images

### Qwen Image Edit LoRA Node

1. Add the "WaveSpeedAI Qwen Image Edit LoRA" node to your workflow
2. Connect your WaveSpeed AI API client
3. Provide a single image to edit (URL or path)
4. Enter your editing prompt (supports Chinese and English)
5. Provide the URL to your first LoRA model file and set its scale (0.0 to 4.0)
6. Optionally add up to 2 more LoRA models with individual scale settings
7. Configure dimensions and options (optional)
8. Execute the workflow to generate LoRA-guided edited images

### Qwen Image Edit Plus LoRA Node

1. Add the "WaveSpeedAI Qwen Image Edit Plus LoRA" node to your workflow
2. Select the model variant: **Qwen Edit Plus LoRA** or **Qwen Edit 2511 LoRA** (multi-person editing, improved consistency)
3. Connect your WaveSpeed AI API client
4. Provide up to 3 reference images (comma-separated URLs or paths)
5. Enter your editing prompt (supports Chinese and English)
6. Provide the URL to your first LoRA model file and set its scale (0.0 to 4.0)
7. Optionally add up to 2 more LoRA models with individual scale settings
8. Configure dimensions and options (optional)
9. Execute the workflow to generate LoRA-guided edited images

### Bytedance Seedream V5.0 Lite Node

Same usage as Seedream V4.5, with higher minimum resolution (1440px) at a lower price point ($0.035/image).

1. Add the "Bytedance Seedream V5.0 Lite" node to your workflow
2. Connect your WaveSpeed AI API client (optional if key is in Settings)
3. Enter your text prompt
4. Select a size preset or use custom width/height (1440-4096px)
5. Execute the workflow to generate images

**Note:** Sequential, Edit, and Edit Sequential variants follow the same patterns as their V4.5 counterparts.

### Qwen Image Max Node

1. Add the "Qwen Image Max" node to your workflow
2. Connect your WaveSpeed AI API client (optional if key is in Settings)
3. Enter your text prompt (max 800 characters)
4. Configure dimensions (optional, default 1024x1024, range 256-1536)
5. Set seed for reproducibility (optional)
6. Execute the workflow to generate images

**Note:** Qwen Image Max has a simplified parameter set — no output format, sync mode, or base64 output options.

### Qwen Image Max Edit Node

1. Add the "Qwen Image Max Edit" node to your workflow
2. Connect your WaveSpeed AI API client (optional if key is in Settings)
3. Provide up to 6 reference images (comma-separated URLs)
4. Enter your editing prompt
5. Configure dimensions and seed (optional)
6. Execute the workflow to edit images

### JibMix Qwen Image Node

1. Add the "JibMix Qwen Image" node to your workflow
2. Connect your WaveSpeed AI API client (optional if key is in Settings)
3. Enter your text prompt (optimized for portrait generation)
4. Configure dimensions, seed, and output format (optional)
5. Execute the workflow to generate images

### Bytedance Dreamina Text-to-Image Node

1. Add the "Bytedance Dreamina Text-to-Image" node to your workflow
2. Select the model variant: **Dreamina V3.1** (default) or **Dreamina V3.0**
3. Connect your WaveSpeed AI API client (optional if key is in Settings)
4. Enter your text prompt
5. Configure dimensions (optional, default 1328x1328, range 512-2048)
6. Set seed and prompt expansion options (optional)
7. Execute the workflow to generate images

### Bytedance Dreamina Edit Node

1. Add the "Bytedance Dreamina Edit" node to your workflow
2. Connect your WaveSpeed AI API client (optional if key is in Settings)
3. Provide a single image URL to edit
4. Enter your editing prompt
5. Configure dimensions and seed (optional)
6. Execute the workflow to edit the image

### Qwen Image Layered Node

1. Add the "WaveSpeedAI Qwen Image Layered" node to your workflow
2. Connect your WaveSpeed AI API client
3. Provide the image to decompose (URL or path)
4. Set the number of layers (2-8, default 4)
5. Optionally enter a prompt to guide layer decomposition
6. Execute the workflow to receive RGB image layers and their alpha masks

## API Configuration

You'll need a WaveSpeed AI API key to use these nodes. There are three ways to provide your API key, checked in this priority order (Settings highest, config.ini lowest):

### 1. ComfyUI Settings (Recommended, Highest Priority)
Go to **Settings > ERPK > API Keys** (or right-click canvas > **ERPK Settings**) and enter your WaveSpeed AI API key.
Keys configured here are stored in your user settings, not in workflows, so they won't leak when sharing.
In multi-user installations, each user's keys are resolved separately.

### 2. Direct Node Input
Enter your API key directly in the WaveSpeedAI Client node's `api_key` field.

### 3. Config File (Lowest Priority)
Create or edit `config.ini` in the wavespeed folder:

```ini
[API]
WAVESPEED_API_KEY = your-api-key-here
```

**Note:** The API client will try each method in order until it finds a valid key. This lets you keep a key in config.ini for deployments while still supporting direct input for testing.

For detailed API reference and parameters:
- [Bytedance Seedream V4 API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4)
- [Bytedance Seedream V4 Sequential API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-sequential)
- [Bytedance Seedream V4 Edit API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-edit)
- [Bytedance Seedream V4 Edit Sequential API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v4-edit-sequential)
- [Qwen Image Text-to-Image API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-text-to-image)
- [Qwen Image Text-to-Image 2512 API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-text-to-image-2512)
- [Qwen Image Edit API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit)
- [Qwen Image Edit Plus API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-plus)
- [Qwen Image Edit 2511 API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-2511)
- [Qwen Image Multiple Angles API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-2509-multiple-angles)
- [Qwen Image Multiple Angles (96 poses) API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-multiple-angles)
- [Qwen Image 3.0 Edit API Documentation](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-qwen-image-3.0-edit)
- [Qwen Image 3.0 Text-to-Image API Documentation](https://wavespeed.ai/docs/docs-api/alibaba/alibaba-qwen-image-3.0-text-to-image)
- [Qwen Image LoRA API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-text-to-image-lora)
- [Qwen Image Text-to-Image 2512 LoRA API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-text-to-image-2512-lora)
- [Qwen Image Edit LoRA API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-lora)
- [Qwen Image Edit Plus LoRA API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-plus-lora)
- [Qwen Image Edit 2511 LoRA API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-edit-2511-lora)
- [Qwen Image Layered API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-layered)
- [Bytedance Seedream V5.0 Lite API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite)
- [Bytedance Seedream V5.0 Lite Sequential API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite-sequential)
- [Bytedance Seedream V5.0 Lite Edit API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite-edit)
- [Bytedance Seedream V5.0 Lite Edit Sequential API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-seedream-v5-0-lite-edit-sequential)
- [Qwen Image Max Text-to-Image API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-max-text-to-image)
- [Qwen Image Max Edit API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/qwen-image-max-edit)
- [JibMix Qwen Image Text-to-Image API Documentation](https://wavespeed.ai/docs/docs-api/wavespeed-ai/jib-mix-qwen-image-text-to-image)
- [Bytedance Dreamina V3.0 Text-to-Image API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-dreamina-v3-text-to-image)
- [Bytedance Dreamina V3.1 Text-to-Image API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-dreamina-v3-1-text-to-image)
- [Bytedance Dreamina V3.0 Edit API Documentation](https://wavespeed.ai/docs/docs-api/bytedance/bytedance-dreamina-v3-edit)

## Troubleshooting

### Nodes Not Appearing in ComfyUI

If the WaveSpeed nodes don't appear in ComfyUI after installation:

1. **Verify Installation Path**: Ensure the erpk folder is directly inside `ComfyUI/custom_nodes/` and contains the wavespeed folder

2. **Check Python Dependencies**: Install all required packages:
```bash
cd ComfyUI/custom_nodes/erpk/wavespeed
pip install -r requirements.txt
```

3. **Restart ComfyUI**: Completely restart ComfyUI after installation

4. **Check Console for Errors**: Look for any error messages in the ComfyUI console when it starts

5. **Verify Import**: Check the ComfyUI console output on startup for a line like:
```
[ERPK] Loaded <N> V3 nodes
```
The WaveSpeed module alone contributes 75 nodes.

### Common Issues

- **"No module named 'pydantic'"**: Install requirements with `pip install pydantic requests pillow`
- **Nodes load but don't work**: Ensure you have a valid WaveSpeed API key
- **Import errors**: Make sure you're using the correct directory structure as shown above

## Finding Nodes in ComfyUI

All WaveSpeed nodes are located under the **ERPK/WaveSpeedAI** category:

1. Right-click on the ComfyUI canvas
2. Select "Add Node"
3. Navigate to: **ERPK → WaveSpeedAI**
4. Select your desired node

**Available nodes (75 total):**

Client & I/O:
- WaveSpeed Client
- WaveSpeed Preview Video
- WaveSpeed Save Audio
- WaveSpeed Upload Image

Image (ByteDance Seedream):
- Bytedance Seedream V4 / V4 Sequential / V4 Edit / V4 Edit Sequential
- Bytedance Seedream V4.5 / V4.5 Sequential / V4.5 Edit / V4.5 Edit Sequential
- Bytedance Seedream V5.0 Lite / V5.0 Lite Sequential / V5.0 Lite Edit / V5.0 Lite Edit Sequential
- Bytedance Seedream V5.0 Pro / V5.0 Pro Edit / V5.0 Pro Layers
- Bytedance Seedream V5.5 / V5.5 Edit / V5.5 Layers
- Bytedance Seedream V5.0 Flash / V5.0 Flash Edit / V5.0 Flash Layers

Image (FLUX):
- FLUX.2 Pro / FLUX.2 Pro Edit

Image (Qwen):
- Qwen Image 2.0 Text-to-Image
- Qwen Image 2.0 Edit
- Qwen Image 3.0 Text-to-Image
- Qwen Image 3.0 Edit
- Qwen Image Text-to-Image
- Qwen Image Edit
- Qwen Image Edit Plus
- Qwen Image Multiple Angles
- Qwen Image Multiple Angles (96 poses)
- Qwen Image LoRA
- Qwen Image Edit LoRA
- Qwen Image Edit Plus LoRA
- Qwen Image Layered
- Qwen Image Max
- Qwen Image Max Edit
- JibMix Qwen Image

Image (ByteDance Dreamina):
- Bytedance Dreamina Text-to-Image
- Bytedance Dreamina Edit

Video:
- Bytedance Seedance 2.0 Text-to-Video
- Bytedance Seedance 2.0 Image-to-Video
- Bytedance Seedance 2.5 Text-to-Video
- Bytedance Seedance 2.5 Image-to-Video
- Bytedance Seedance 2.5 Video Edit
- Bytedance Seedance 2.5 Video Extend
- MiniMax H3 Text-to-Video
- MiniMax H3 Image-to-Video
- MiniMax H3 Reference-to-Video
- MiniMax H3 Video Edit
- MiniMax H3 Video Extend
- MiniMax H3 Text-to-Image (image)
- MiniMax H3 Image Edit (image)
- MiniMax H3 LoRA Stack (config)
- Alibaba WAN 2.7 Text-to-Video
- Alibaba WAN 2.7 Image-to-Video
- Alibaba WAN 2.7 Video Extend
- Kling Elements
- Kling 2.5 Turbo Text-to-Video
- Kling 2.5 Turbo Image-to-Video
- Kling 2.6 Text-to-Video
- Kling 2.6 Image-to-Video
- Kling 3.0 Text-to-Video
- Kling 3.0 Image-to-Video
- Kling O3 Text-to-Video
- Kling O3 Image-to-Video
- Lightricks LTX 2 Pro Text-to-Video
- Lightricks LTX 2 Pro Image-to-Video
- WaveSpeed LTX 2.3 Text-to-Video
- WaveSpeed LTX 2.3 Image-to-Video

## Versioning

This package follows **Calendar Versioning (CalVer)**: `YYYY.MM.PATCH`

**Current Version:** 2026.9.11

- Major changes are released monthly
- Patch releases for bug fixes within the month
- Breaking changes will be clearly documented in release notes

### Version History

See the [project changelog on GitHub Releases](https://github.com/eRepublik-Labs/comfyui-nodes-erpk/releases) for the authoritative history. Notable WaveSpeed additions in the 2026.4.x and 2026.5.x series:
- **Video generation** — Seedance 2.0, Alibaba WAN 2.7 (T2V/I2V/Extend), Kling 2.5 Turbo (I2V/T2V), Kling 2.6 (I2V/T2V Std/Pro), Kling 3.0 (T2V/I2V Std/Pro/4K) with full parameter surface, Kling O3 (T2V/I2V Std/Pro with element_list on Pro), Kling Elements, WaveSpeed LTX 2.3, Lightricks LTX 2 Pro
- **Image generation** — Qwen Image 2.0 family (replaces 12 Qwen 1.x nodes long-term), Seedream V5.0 Lite family, ByteDance Dreamina V3.0/V3.1
- **Infrastructure** — multi-user settings resolution, API-key masked preview, Preview Anything integration for all video node outputs, dual-input pattern (IMAGE tensor + URL fallback) on all Kling i2v nodes

## License

MIT License

## Support

For issues and questions, please refer to the WaveSpeed AI documentation or create an issue in this repository.
