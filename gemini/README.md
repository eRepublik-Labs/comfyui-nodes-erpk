# Gemini API Integration for ComfyUI

Complete Google Gemini API integration providing text generation, vision analysis, multi-turn conversations, image generation, image editing, **video generation (Omni Flash)**, and safety controls for ComfyUI workflows.

**Version:** 2026.11.11
**Category in ComfyUI:** `ERPK/Gemini`
**SDK requirement:** `google-genai>=2.6.0` (per `gemini/requirements.txt`). Omni Flash needs it: 2.2.0 sends `response_format.aspect_ratio` as `aspectRatio`, which the API rejects

## Features

- **Text Generation** - Gemini 4 Neon, 4 Carbon, 4 Hydrogen, 4 Argon (deprecated), 3.1 Pro Preview, 3.8, 3.7, 3.6 and 3.5 Flash, and 3.5 Flash-Lite
- **Vision Analysis** - Analyze images with Gemini's multimodal capabilities
- **Image Generation** - Generate images from text descriptions
- **Image Editing** - Edit and modify images with natural language prompts (up to 14 reference images)
- **Video Generation (Omni Flash)** - Generate 3-15 second videos with sound from text, a start image or reference images
- **Multi-turn Conversations** - Maintain chat history across requests
- **System Instructions** - Set persistent instructions to guide model behavior
- **Safety Settings** - Configure content safety filters with presets or custom thresholds
- **Full ComfyUI Integration** - Native node types, workflow compatibility

## Installation

### Prerequisites

- ComfyUI installed and running
- Python 3.10 or higher
- Google API key ([get one here](https://aistudio.google.com/app/apikey))

### Steps

1. **Navigate to ComfyUI custom_nodes directory:**
   ```bash
   cd /path/to/ComfyUI/custom_nodes/
   ```

2. **Clone the repository as 'erpk':**
   ```bash
   git clone https://github.com/eRepublik-Labs/comfyui-nodes-erpk.git erpk
   ```

3. **Install dependencies:**
   ```bash
   cd erpk
   pip install -r gemini/requirements.txt
   ```

4. **Configure API key** (choose one method, checked in priority order):

   **Method 1: ComfyUI Settings** (Recommended, highest priority)
   Go to **Settings > ERPK > API Keys** and enter your Google API key. You can also access this via right-click canvas > **ERPK Settings**.
   Keys configured here are stored in your user settings, not in workflows, so they won't leak when sharing.
   In multi-user installations, each user's keys are resolved separately.

   **Method 2: In ComfyUI Node**
   Enter API key directly in the Gemini API Config node (not recommended for shared workflows)

   **Method 3: config.ini File** (lowest priority)
   ```ini
   # Edit gemini/config.ini
   [gemini]
   # api_key = YOUR_GOOGLE_API_KEY_HERE
   ```

5. **Restart ComfyUI**

6. **Verify installation:**
   - Look for the `ERPK/Gemini` category in ComfyUI node menu
   - Should see 11 nodes available (9 Gemini, 2 Omni)

## Available Nodes

### Core Nodes

#### Gemini API Config
Initializes the Gemini API client. Optional if API key is configured via ComfyUI Settings or config.ini — Gemini nodes can run standalone.

**Inputs:**
- `api_key`: Optional API key (uses Settings/config if empty)

**Outputs:**
- `client`: Gemini API client instance

---

#### Gemini Text Generation
General-purpose text generation and completion.

**Inputs:**
- `client`: Gemini API client (optional)
- `prompt`: Text prompt
- `model`: gemini-4-hydrogen (default), gemini-4-neon, gemini-4-carbon, gemini-4-argon (deprecated, served by 4 Carbon starting 2026-12-15), gemini-3.1-pro-preview, gemini-3.8-flash, gemini-3.7-flash (deprecated, served by 3.8 Flash), gemini-3.6-flash, gemini-3.5-flash (deprecated, served by 3.6 Flash), gemini-3.5-flash-lite
- `temperature`: 0.0-2.0 (creativity level, default: 0.7). Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon ignore temperature, top_p and top_k
- `max_tokens`: 256-65536 (output length, default: 8192). Google recommends at least 32768 for Gemini 4 Argon and 4 Carbon, and 65536 for 4 Hydrogen. Thinking counts toward it; a reply cut off at the limit raises an error
- `top_p`: 0.0-1.0 (nucleus sampling, default: 0.95, set 0.0 to disable)
- `top_k`: 0-100 (top-k sampling, default: 40, set 0 to disable)
- `stop_sequences`: Newline-separated sequences where generation stops (max 5)
- `response_mime_type`: Output format - "default", "text/plain", or "application/json"
- `response_schema`: JSON schema for structured output (used with application/json)
- `thinking_level`: Reasoning depth - "none" (default), "minimal", "low", "medium", "high", "xhigh". "none" sends no setting, so the model thinks at its own default level rather than turning thinking off. The node raises "minimal" to "low" on 4 Neon, 4 Carbon, 4 Hydrogen, 4 Argon, 3.1 Pro Preview, 3.7 Flash and 3.8 Flash, which reject it. Only 4 Hydrogen and 4 Neon take "xhigh"; every other model gets "high"

**Outputs:**
- `response`: Generated text

**Example Uses:**
- Text completion and expansion
- Creative writing
- Content generation
- Text transformation
- **JSON mode**: Set response_mime_type to "application/json" for structured data extraction
- **Deep reasoning**: Set thinking_level to "high" for complex analytical tasks

---

#### Gemini Chat
Multi-turn conversation with message history preservation.

**Inputs:**
- `client`: Gemini API client (optional)
- `prompt`: Your message
- `model`: gemini-4-hydrogen (default), gemini-4-neon, gemini-4-carbon, gemini-4-argon (deprecated, served by 4 Carbon starting 2026-12-15), gemini-3.1-pro-preview, gemini-3.8-flash, gemini-3.7-flash (deprecated, served by 3.8 Flash), gemini-3.6-flash, gemini-3.5-flash (deprecated, served by 3.6 Flash), gemini-3.5-flash-lite
- `chat_session`: Previous chat session (optional, connects from previous chat node)
- `reset_conversation`: Start new conversation (default: false)
- `temperature`: 0.0-2.0 (default: 0.7). Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon ignore temperature, top_p and top_k
- `max_tokens`: 256-65536 (default: 8192). Google recommends at least 32768 for Gemini 4 Argon and 4 Carbon, and 65536 for 4 Hydrogen. Thinking counts toward it; a reply cut off at the limit raises an error
- `top_p`: 0.0-1.0 (nucleus sampling, default: 0.95, set 0.0 to disable)
- `top_k`: 0-100 (top-k sampling, default: 40, set 0 to disable)
- `stop_sequences`: Newline-separated sequences where generation stops (max 5)
- `response_mime_type`: Output format - "default", "text/plain", or "application/json"
- `response_schema`: JSON schema for structured output (used with application/json)
- `thinking_level`: Reasoning depth - "none" (default), "minimal", "low", "medium", "high", "xhigh". "none" sends no setting, so the model thinks at its own default level rather than turning thinking off. The node raises "minimal" to "low" on 4 Neon, 4 Carbon, 4 Hydrogen, 4 Argon, 3.1 Pro Preview, 3.7 Flash and 3.8 Flash, which reject it. Only 4 Hydrogen and 4 Neon take "xhigh"; every other model gets "high"

**Outputs:**
- `response`: Chat response
- `chat_session`: Updated chat session (connect to next chat node)

**Features:**
- Maintains conversation context automatically
- Connect multiple chat nodes to continue conversations
- Each turn sends the system instruction and safety settings of the client connected to that node, so connect the configured client to every Chat node in a chain
- Reset conversation to start fresh
- Supports JSON mode for structured responses in conversations

---

#### Gemini Vision
Analyze images with questions or instructions.

**Inputs:**
- `client`: Gemini API client (optional)
- `image`: ComfyUI image tensor (supports batches)
- `prompt`: Question or instruction about the image(s)
- `model`: gemini-4-hydrogen (default), gemini-4-neon, gemini-4-carbon, gemini-4-argon (deprecated, served by 4 Carbon starting 2026-12-15), gemini-3.1-pro-preview, gemini-3.8-flash, gemini-3.7-flash (deprecated, served by 3.8 Flash), gemini-3.6-flash, gemini-3.5-flash (deprecated, served by 3.6 Flash), gemini-3.5-flash-lite
- `max_tokens`: 256-65536 (default: 8192). Google recommends at least 32768 for Gemini 4 Argon and 4 Carbon, and 65536 for 4 Hydrogen. Thinking counts toward it; a reply cut off at the limit raises an error
- `temperature`: 0.0-2.0 (default: 0.4, lower for more factual). Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon ignore temperature, top_p and top_k
- `top_p`: 0.0-1.0 (nucleus sampling, default: 0.95, set 0.0 to disable)
- `top_k`: 0-100 (top-k sampling, default: 40, set 0 to disable)
- `stop_sequences`: Newline-separated sequences where generation stops (max 5)
- `response_mime_type`: Output format - "default", "text/plain", or "application/json"
- `response_schema`: JSON schema for structured output (used with application/json)
- `thinking_level`: Reasoning depth - "none" (default), "minimal", "low", "medium", "high", "xhigh". "none" sends no setting, so the model thinks at its own default level rather than turning thinking off. The node raises "minimal" to "low" on 4 Neon, 4 Carbon, 4 Hydrogen, 4 Argon, 3.1 Pro Preview, 3.7 Flash and 3.8 Flash, which reject it. Only 4 Hydrogen and 4 Neon take "xhigh"; every other model gets "high"
- `media_resolution`: Tokens spent on each input image - "default", "low", "medium", "high". "low" costs about a quarter of "high" (296 against 1129 prompt tokens for a small image, measured on 4 Carbon and 4 Hydrogen). "default" sends nothing, which Gemini bills like "high". Gemini Detect has the same widget

**Outputs:**
- `analysis`: Text analysis of the image(s)

**Example Uses:**
- Image description and captioning
- Visual question answering
- Object detection and counting
- Scene analysis
- Text extraction from images
- **Structured extraction**: Use JSON mode to extract structured data from images (e.g., product info, receipts, forms)

---

#### Gemini Image Generation
Generate images from text descriptions using Gemini's image generation models.

**Inputs:**
- `prompt`: Text description of the image to generate
- `client`: Optional Gemini API client (from Gemini API Config node)
- `model`: gemini-nano-banana-3 (default, recommended; 1K-8K, transparent background), gemini-nano-banana-2.1, gemini-3.1-flash-image (deprecated in favour of Nano Banana 2.1, keeps the only 0.5K tier), gemini-3.1-flash-lite-image (Nano Banana 2 Lite, 1K only), or gemini-3-pro-image (professional)
- `temperature`: 0.0-2.0 (default: 1.0, higher for more creativity). The image models report a maximum of 1.0; higher values are accepted without error but have no documented effect
- `aspect_ratio`: Image dimensions - 14 ratios for Nano Banana 3, Nano Banana 2.1 and 3.1 Flash (including 1:4, 4:1, 1:8, 8:1). 3.1 Flash Lite and 3 Pro have no 1:4, 4:1, 1:8 or 8:1 and use the closest supported ratio instead
- `image_size`: Resolution - "default", "0.5K", "1K", "2K", "4K", "8K". Nano Banana 3 takes 1K-8K, 3.1 Flash 0.5K-4K, Nano Banana 2.1 and 3 Pro 1K-4K, 3.1 Flash Lite 1K only. A size above the model's largest uses its largest (8K on Nano Banana 2.1 sends 4K); 0.5K on a model without it uses its smallest. One 8K image bills about $0.34
- `response_modalities`: "IMAGE" (image only) or "TEXT+IMAGE" (image + text description)
- `enable_google_search`: Enable Google Search grounding (Nano Banana 3, Nano Banana 2.1, 3.1 Flash and 3 Pro; ignored on 3.1 Flash Lite, which does not support it)
- `background`: "default" sends nothing. "transparent" asks Nano Banana 3 for a PNG with an alpha channel, and the `mask` output holds 1 - alpha. Any other model raises before the request: `background 'transparent' is not supported by gemini-nano-banana-2.1; models that accept it: gemini-nano-banana-3`
- `thinking`: "default" sends none, so the model thinks at its own level. Nano Banana 3 takes "minimal", "medium" and "high"; Nano Banana 2.1, 3.1 Flash and 3.1 Flash Lite take "high"; 3 Pro has no measured level, so it takes none. Any other choice raises before the request and names the models that accept the level

**Outputs:**
- `image`: Generated image (ComfyUI IMAGE tensor)
- `description`: Text description (only when response_modalities is TEXT+IMAGE)
- `mask`: 1 - alpha of the image, as LoadImage builds it; all zeros, at the image's height and width, for an opaque image

**Features:**
- Credentials resolved from ComfyUI Settings or config.ini
- Direct image output compatible with all ComfyUI image nodes
- Five image models: Nano Banana 3 (default; 8K, transparent background), Nano Banana 2.1, 3.1 Flash, 3.1 Flash Lite (fastest, cheapest), 3 Pro (professional quality)
- Each Nano Banana 3 call gets at least a 15-minute timeout, and an image call that times out is not sent again, because Google may already have billed it. One 8K call took 23 s (measured 2026-12-09)
- Configurable creativity with temperature
- Full aspect ratio support (up to 14 options)
- Resolution control from 0.5K to 8K
- Google Search grounding for factually accurate images

**Example Prompts:**
- "A futuristic cityscape at sunset with flying cars"
- "A cute robot holding a bouquet of flowers, digital art"
- "Professional photo of a coffee cup on a wooden table, warm lighting"

**Note:** This node generates images, not text. The output is a ComfyUI IMAGE that can be saved, previewed, or processed with other nodes.

---

#### Gemini Image Edit
Edit and modify existing images using text prompts with Gemini's image generation models.

**Inputs:**
- `image`: Input image(s) to edit (up to 14 reference images). Use ComfyUI's **Batch Images** node to combine multiple images.
- `prompt`: Text description of how to modify the image(s)
- `client`: Optional Gemini API client (from Gemini API Config node)
- `model`: gemini-nano-banana-3 (default, recommended; 1K-8K, transparent background), gemini-nano-banana-2.1, gemini-3.1-flash-image (deprecated in favour of Nano Banana 2.1, keeps the only 0.5K tier), gemini-3.1-flash-lite-image (Nano Banana 2 Lite, 1K only), or gemini-3-pro-image (professional)
- `temperature`: 0.0-2.0 (default: 1.0, higher for more creativity). The image models report a maximum of 1.0; higher values are accepted without error but have no documented effect
- `aspect_ratio`: Image dimensions - 14 ratios for Nano Banana 3, Nano Banana 2.1 and 3.1 Flash (including 1:4, 4:1, 1:8, 8:1). 3.1 Flash Lite and 3 Pro have no 1:4, 4:1, 1:8 or 8:1 and use the closest supported ratio instead
- `image_size`: Resolution - "default", "0.5K", "1K", "2K", "4K", "8K". Nano Banana 3 takes 1K-8K, 3.1 Flash 0.5K-4K, Nano Banana 2.1 and 3 Pro 1K-4K, 3.1 Flash Lite 1K only. A size above the model's largest uses its largest (8K on Nano Banana 2.1 sends 4K); 0.5K on a model without it uses its smallest. One 8K image bills about $0.34
- `response_modalities`: "IMAGE" (image only) or "TEXT+IMAGE" (image + text description)
- `enable_google_search`: Enable Google Search grounding (Nano Banana 3, Nano Banana 2.1, 3.1 Flash and 3 Pro; ignored on 3.1 Flash Lite, which does not support it)
- `background`: "default" sends nothing. "transparent" asks Nano Banana 3 for a PNG with an alpha channel, and the `mask` output holds 1 - alpha. Any other model raises before the request: `background 'transparent' is not supported by gemini-nano-banana-2.1; models that accept it: gemini-nano-banana-3`
- `thinking`: "default" sends none, so the model thinks at its own level. Nano Banana 3 takes "minimal", "medium" and "high"; Nano Banana 2.1, 3.1 Flash and 3.1 Flash Lite take "high"; 3 Pro has no measured level, so it takes none. Any other choice raises before the request and names the models that accept the level
- `additional_images`: Optional additional reference images (combined with primary image input, up to 14 total)

**Outputs:**
- `image`: Edited image (ComfyUI IMAGE tensor)
- `description`: Text description (only when response_modalities is TEXT+IMAGE)
- `mask`: 1 - alpha of the image, as LoadImage builds it; all zeros, at the image's height and width, for an opaque image

**Features:**
- Credentials resolved from ComfyUI Settings or config.ini
- Gemini 3 models support up to 14 reference images (up to 6 objects, up to 5 humans)
- Image-to-image editing with natural language instructions
- Compatible with all ComfyUI image nodes
- Full aspect ratio support (up to 14 options)
- Resolution control from 0.5K to 8K
- Google Search grounding for factual accuracy in edits

**Example Use Cases:**
- "Add a wizard hat to this cat"
- "Change the background to a sunset beach scene"
- "Make the lighting more dramatic and cinematic"
- "Remove the background and replace with solid white"
- "Add raindrops to the window in this image"
- "Combine these two images into a single composition"

**Multi-Image Examples:**
- Provide dress image + model image: "Put the dress from the first image on the person in the second image"
- Provide logo + product image: "Add this logo to the product packaging"
- Provide style reference + content image: "Apply the artistic style from the first image to the second image"

**Referencing Images in Prompts:**
Gemini understands images by position and content. You can reference them as:
- **By order:** "the first image", "the second image", "image 1", "image 2"
- **By content:** "the person wearing red", "the logo", "the background"
- **By role:** "the style reference", "the subject", "the product"

**Note:** Gemini 3 Pro Image supports up to 14 reference images (up to 6 objects, up to 5 humans for character consistency).

---

#### Gemini System Instruction
Set a system-level instruction to guide model behavior.

**Inputs:**
- `client`: Gemini API client
- `system_instruction`: Instructions to guide the model

**Outputs:**
- `client`: Updated client with system instruction

**Example Instructions:**
- "You are a helpful assistant that responds in JSON format."
- "Always respond in a friendly, casual tone."
- "Focus on technical accuracy and provide code examples."

**Note:** System instructions persist for all subsequent requests with this client, image generation and editing included. An instruction written for text replies can make an image model refuse. Asked to end every reply with a token, Nano Banana 2.1 returned IMAGE_RECITATION for a prompt it drew without the instruction (one probe). Gemini Chat uses the client connected to each Chat node, so connect this client to every Chat node in a chain.

---

#### Gemini Safety Settings
Configure content safety filters.

**Inputs:**
- `client`: Gemini API client
- `preset`: balanced (default), strict, permissive, or custom
- `harassment`: none/low/medium/high (for custom preset)
- `hate_speech`: none/low/medium/high (for custom preset)
- `sexually_explicit`: none/low/medium/high (for custom preset)
- `dangerous_content`: none/low/medium/high (for custom preset)

**Outputs:**
- `client`: Updated client with safety settings

**Presets:**
- **strict**: Block low and above for all categories (safest)
- **balanced**: Block medium and above (recommended)
- **permissive**: Block only high severity content

---

### Gemini Omni Video Generation

Generate 3-15 second video with sound at 24 FPS, 360p to 4k, with Gemini Omni Flash 1.2 (`gemini-omni-1.2-flash`).

This model runs on Google's Interactions API and returns the
video directly, so a generation completes in a single call with no polling.
That call gets at least a 15-minute timeout, because a 1080p or 4k render can outlast
the 5-minute default.

**Inputs:**
- `prompt`: What the video should show. Negative prompts are unsupported — state exclusions inline ("Do not show text on screen")
- `client`: Gemini API client (optional when the key is in ComfyUI Settings)
- `image`: Optional start image. Connecting one switches the model to image-to-video
- `aspect_ratio`: 16:9 (landscape) or 9:16 (portrait)
- `output_directory`: Where to save the video (default: ComfyUI output folder)
- `seed`: Cache control only — Omni Flash takes no API seed, so this is never sent. A fixed seed reuses the video you already paid for; -1 regenerates every queue
- `resolution`: 360p, 720p (default), 1080p or 4k. Google upscales 1080p and 4k; those come back as a Files API download because they exceed the 4MB inline limit. That delivery requires Google to store the interaction (`store=true`); the node deletes the downloaded file right after
- `duration_seconds`: Clip length, 3-15 seconds (default: 10)

**Outputs:**
- `video_path`: Path to the generated video file (.mp4)

**Not supported by this model:** system instructions, temperature, top_p, stop
sequences, negative prompts and audio-reference upload. This node does not expose
interpolation between first and last frames. All output carries a SynthID watermark.

---

### Gemini Omni Reference to Video

Generate 3-15 second video with sound that features the people, objects or style shown in reference
images (`reference_to_video` task).

**Inputs:**
- `prompt`: What the video should show. Cite references as `<IMAGE_REF_0>`, `<IMAGE_REF_1>`, ... in batch order
- `reference_images`: One to 6 reference images (use Batch Images to combine several). A batch of more than 6 raises before the request
- `client`, `aspect_ratio`, `resolution`, `output_directory`, `seed`, `duration_seconds`: as on Gemini Omni Video Generation

**Outputs:**
- `video_path`: Path to the generated video file (.mp4)

---

**Omni tasks without a node:** Google does not offer `edit` or `extend` on uploaded videos in
the EEA, Switzerland or the UK, so no node wraps them. The API's task list also names `upscale`,
but `gemini-omni-1.2-flash` rejects it.

---

## Model Comparison

### Text Generation Models

| Model | Best For | Context Window | Notes |
|-------|----------|----------------|-------|
| **gemini-4-neon** | Software engineering, knowledge work and science | 1M tokens | $3/$15 per 1M. Thinking low/medium/high/xhigh, default high (the node raises `minimal` to `low`). Ignores temperature, top_p and top_k |
| **gemini-4-carbon** | Strongest reasoning | 1M tokens | $2/$10 per 1M through 2026-11-30, then $4/$20. Thinking low/medium/high (the node raises `minimal` to `low`). Ignores temperature, top_p and top_k. Each call gets at least a 15-minute timeout, as Google advises; set `max_tokens` to 32768 or more |
| **gemini-4-hydrogen** | Fast coding and agentic work | 1M tokens | **Default**. $1.50/$7.50 per 1M, twice 3.8 Flash until 3.8 Flash's price rises on 2027-01-01. Thinking low/medium/high/xhigh, default high (the node raises `minimal` to `low`); takes `xhigh`, as does 4 Neon. Ignores temperature, top_p and top_k. Google advises `max_tokens` of 65536 |
| **gemini-4-argon** | Flagship reasoning | 1M tokens | Deprecated 2026-12-01: starting 2026-12-15 Google serves these requests with 4 Carbon at Carbon rates. Kept so saved workflows still load. $2/$10 per 1M through 2026-11-30, then $4/$20. Thinking low/medium/high (`minimal` is clamped to `low`). Ignores temperature, top_p and top_k. Each call gets at least a 15-minute timeout, as Google advises; set `max_tokens` to 32768 or more for hard prompts |
| **gemini-3.1-pro-preview** | Most advanced reasoning | 1M tokens | `minimal` thinking is clamped to `low` |
| **gemini-3.8-flash** | Previous-generation Flash | 1M tokens | Same price as 3.6/3.7; the node raises `minimal` thinking to `low` |
| **gemini-3.7-flash** | Previous Flash generation | 1M tokens | Deprecated 2026-10-08: Google serves these requests with 3.8 Flash; `minimal` thinking is clamped to `low` |
| **gemini-3.6-flash** | Improved token efficiency | 1M tokens | Cheaper than 3.5 Flash |
| **gemini-3.5-flash** | Previous default | 1M tokens | Deprecated 2026-10-08: Google serves these requests with 3.6 Flash. Kept so saved workflows still load |

### Image Generation Models

| Model | Best For | Notes |
|-------|----------|-------|
| **gemini-nano-banana-3** | Latest flagship image model | **Default**, Nano Banana 3, 1K-8K, all 14 aspect ratios, Search grounding, transparent background, minimal/medium/high thinking. Same price as Nano Banana 2.1 up to 4K; 8K bills 11,340 image tokens (about $0.34) |
| **gemini-nano-banana-2.1** | Previous flagship image model | Nano Banana 2.1, 1K-4K, all 14 aspect ratios, Search grounding; about half the 3.1 Flash Image price at every size |
| **gemini-3.1-flash-image** | Previous flagship | Nano Banana 2, deprecated 2026-10-06 in favour of Nano Banana 2.1 (no shutdown date); the only model with a 0.5K tier |
| **gemini-3-pro-image** | Professional quality | Nano Banana Pro, best for character consistency (up to 14 reference images) |
| **gemini-3.1-flash-lite-image** | Fast, low-cost generation | Nano Banana 2 Lite, 1K only, no Google Search grounding |

**Note:** Image generation models output images instead of text. `gemini-nano-banana-3` outputs 1K to 8K, `gemini-3.1-flash-image` 0.5K to 4K, `gemini-nano-banana-2.1` and `gemini-3-pro-image` 1K to 4K, and `gemini-3.1-flash-lite-image` 1K only. A larger request gets the model's largest size and a smaller one its smallest.

## Example Workflows

### Simple Text Generation
```
Gemini API Config → Gemini Text Generation → Output
```

### Multi-turn Conversation
```
Gemini API Config → Gemini Chat → Gemini Chat → Gemini Chat → Output
                         ↓              ↓              ↓
                    (chat_session) (chat_session) (chat_session)
```

### Image Analysis
```
Load Image → Gemini API Config → Gemini Vision → Output
```

### Guided Generation with Safety
```
Gemini API Config → Gemini System Instruction → Gemini Safety Settings → Gemini Text Generation
```

### Text to Video
```
Gemini API Config → Gemini Omni Video Generation → [video_path output]
```

### Image to Video
```
Load Image → Gemini API Config → Gemini Omni Video Generation → [video_path output]
```

### Generate Image then Animate
```
Gemini API Config → Gemini Image Generation → Gemini Omni Video Generation → [video_path output]
```

## API Keys and Pricing

### Getting an API Key
1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key and configure it using one of the methods above

### Pricing
Gemini API offers generous free tier quotas. For current pricing, see:
https://ai.google.dev/pricing

The Regional Prompt Builder's scan cost readout reads its rates from `gemini/pricing.json`. A model whose price changes on a known date lists the later rate under `price_changes`, and the estimate uses the rate in effect on the request's UTC date. Gemini 4 Argon and 4 Carbon switch from $2/$10 to $4/$20 per 1M tokens on 2026-12-01, and 3.6, 3.7 and 3.8 Flash from $0.75/$3.75 to $1.50/$7.50 on 2027-01-01.

## Troubleshooting

### "No API key found" error
- Set your API key via ComfyUI Settings (**Settings > ERPK > API Keys**, recommended)
- Or verify your API key is set via the node input or config.ini
- Check that the config.ini file has the correct format

### "Response blocked by safety filters" error
- Your prompt or the model's response triggered safety filters
- Try using the Gemini Safety Settings node to adjust thresholds
- Rephrase your prompt to be less ambiguous

### Import errors
- Ensure you've installed dependencies: `pip install -r requirements.txt`
- Check that you're using Python 3.10 or higher
- Restart ComfyUI after installing dependencies

### Model not available
- Preview models (like gemini-3.1-pro-preview) may have limited availability
- Try gemini-4-hydrogen (the default) as a stable alternative

### Cannot save video file
- Ensure the output directory exists and is writable
- Check disk space
- Try specifying a custom `output_directory` path

## Support

For issues, feature requests, or questions:
- Open an issue on GitHub
- Check the [Gemini API documentation](https://ai.google.dev/docs)

## License

See the main repository LICENSE file for details.
