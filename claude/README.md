# Claude API Integration for ComfyUI

Complete Claude API integration providing text generation, prompt enhancement, vision analysis, and conversational AI capabilities for ComfyUI workflows.

**Version:** 2026.12.1
**Category in ComfyUI:** `ERPK/Claude`

## Features

- **Prompt Enhancement** - Transform simple prompts into detailed descriptions with 51 artistic styles
- **Vision Analysis** - Analyze images with Claude's multimodal capabilities (up to 600 images)
- **Text Generation** - General-purpose text completion and generation
- **Conversations** - Multi-turn dialogues with context preservation
- **Token Management** - Count tokens, estimate costs, automatic context trimming
- **Structured Output** - Schema-constrained JSON via structured outputs
- **Cost Optimization** - Prompt caching, effort control, per-model cost tracking
- **Full ComfyUI Integration** - Native node types, workflow compatibility

## Installation

### Prerequisites

- ComfyUI installed and running
- Python 3.10 or higher
- `anthropic>=2.4.0` (installed by `claude/requirements.txt`; an existing install on an older SDK must upgrade with `pip install -U -r claude/requirements.txt`)
- Anthropic API key ([get one here](https://console.anthropic.com/settings/keys))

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
   pip install -r claude/requirements.txt
   ```

4. **Configure API key** (choose one method):

   When multiple methods are configured, they are checked in priority order: Settings > Node widget > config.ini.

   **Method 1: ComfyUI Settings** (Recommended, highest priority)
   Go to **Settings > ERPK > API Keys** (or right-click canvas > **ERPK Settings**) and enter your Anthropic API key.
   Keys configured here are stored in your user settings, not in workflows, so they won't leak when sharing.
   In multi-user installations, each user's keys are resolved separately.

   **Method 2: In ComfyUI Node**
   Enter API key directly in the Claude API Client node (not recommended for shared workflows)

   **Method 3: config.ini File** (lowest priority)
   ```ini
   # Edit claude/config.ini
   [claude]
   # api_key = YOUR_API_KEY_HERE
   ```

5. **Restart ComfyUI**

6. **Verify installation:**
   - Look for `ERPK/Claude` category in ComfyUI node menu
   - Should see 10 nodes available

## Available Nodes

### Core Nodes

#### Claude API Client
Initializes the Claude API client. Optional if API key is configured in ComfyUI Settings — generation nodes can run standalone.

**Inputs:**
- `model`: claude-sonnet-5-5 (default), claude-sonnet-5, claude-opus-5-5, claude-opus-5, claude-fable-5-2, claude-fable-5-1, claude-fable-5, claude-haiku-5-5
- `api_key`: Optional API key (uses Settings/config if empty)
- `enable_streaming`: Enable streaming responses
- `enable_caching`: Send automatic prompt caching (see [Prompt Caching](#prompt-caching))
- `speed`: `standard` (default) or `fast` (see [Fast Mode](#fast-mode)); fast works on Opus 5.5 and Fable 5.2 only
- `cache_ttl`: `5m` (default) or `1h`, the lifetime of a prompt-cache write; no effect with `enable_caching` off

**Outputs:**
- `client`: Claude API client instance

#### Claude Prompt Enhancer
**PRIMARY FEATURE** - Transforms simple prompts into detailed, styled descriptions.

**Inputs:**
- `client`: Claude API client (optional)
- `prompt`: Simple prompt (e.g., "a cat")
- `style`: 51 styles (photorealistic, cinematic, fantasy, cyberpunk, anime, etc.)
- `detail_level`: minimal, moderate, detailed, ultra-detailed
- `temperature`: Ignored. Current Claude models reject it, so it is never sent; kept so saved workflows load
- `max_tokens`: 256-128000 (default 8192; thinking counts toward it)
- `use_streaming`: Enable streaming
- `model`: Model override for this call, or inherit the client's model (default)
- `effort`: (model default), low, medium, high, xhigh, max. (model default) leaves the model's own default
- `thinking`: adaptive (default) or off (see [Thinking](#thinking))

**Outputs:**
- `enhanced_prompt`: Detailed, styled prompt

**Example:**
- Input: "a cat"
- Style: photorealistic
- Output: "A majestic orange tabby cat with piercing emerald eyes, sitting regally on a plush velvet cushion. Soft, diffused studio lighting creates gentle shadows highlighting the cat's luxurious fur texture. Shot with 85mm lens at f/2.8 for shallow depth of field, with bokeh background. Professional pet photography, 8K resolution, photorealistic rendering..."

### Vision Nodes

#### Claude Vision Analysis
Analyzes images using Claude's multimodal capabilities.

**Inputs:**
- `client`: Claude API client (optional)
- `image`: IMAGE batch; the node sends every image in it
- `question`: Question or instruction about the image
- `additional_images`: Optional, sent after the primary batch (up to 600 images in total)
- `detail_level`: low, medium, high
- `max_tokens`: 256-128000 (default 8192; thinking counts toward it)
- `model`: Model override for this call, or inherit the client's model (default)
- `effort`: (model default), low, medium, high, xhigh, max. (model default) leaves the model's own default
- `thinking`: adaptive (default) or off (see [Thinking](#thinking))

**Outputs:**
- `analysis`: Detailed image analysis text

**Use Cases:**
- Generate image captions for training data
- Reverse-engineer prompts from images
- Quality assessment and feedback
- Extract structured information from images

### Text Generation Nodes

#### Claude Text Generation
General-purpose text generation.

**Inputs:**
- `client`: Claude API client (optional)
- `prompt`: User prompt
- `system_prompt`: Optional system prompt
- `temperature`: Ignored. Current Claude models reject it, so it is never sent; kept so saved workflows load
- `max_tokens`: 256-128000 (default 8192; thinking counts toward it)
- `use_streaming`: Enable streaming
- `model`: Model override for this call, or inherit the client's model (default)
- `effort`: (model default), low, medium, high, xhigh, max. (model default) leaves the model's own default
- `thinking`: adaptive (default) or off (see [Thinking](#thinking))

**Outputs:**
- `response`: Generated text

### Conversation Nodes

#### Claude Conversation
Multi-turn conversations with message history.

**Inputs:**
- `client`: Claude API client (optional)
- `prompt`: Your message
- `conversation_history`: Previous conversation state (connect from previous node)
- `system_prompt`: Optional (only for new conversations)
- `auto_trim`: Auto-trim old messages to fit the context window of the model this node calls
- `reset_conversation`: Start fresh conversation
- `temperature`: Ignored. Current Claude models reject it, so it is never sent; kept so saved workflows load
- `max_tokens`: 256-128000 (default 8192; thinking counts toward it)
- `model`: Model override for this call, or inherit the client's model (default)
- `effort`: (model default), low, medium, high, xhigh, max. (model default) leaves the model's own default
- `thinking`: adaptive (default) or off (see [Thinking](#thinking))

**Outputs:**
- `response`: Claude's response
- `conversation_history`: Updated conversation state (connect to next conversation node)

#### Claude Conversation Info
Display conversation statistics and token usage.

**Inputs:**
- `conversation_history`: Conversation state to inspect

**Outputs:**
- `info`: Formatted statistics (message counts, token usage, context %)

### Utility Nodes

#### Claude Token Counter
Count tokens and estimate API costs.

**Inputs:**
- `text`: Text to analyze
- `model`: Model for pricing, and for the API count when you connect a client
- `client`: Optional (for accurate counting). If the API refuses the count, the node fails with the API's error instead of estimating

**Outputs:**
- `token_count`: Number of tokens
- `summary`: Formatted analysis with cost estimates

#### Claude Usage Stats
Display cumulative token usage and costs for a client.

**Inputs:**
- `client`: Claude API client
- `reset_stats`: Reset stats after displaying

**Outputs:**
- `stats`: formatted usage statistics. Usage Stats prices each response by the model that answered it (input, output, cache reads, 5-minute and 1-hour cache writes), at that model's fast rates when the response ran fast. It lists a model missing from `pricing.json`, or a fast response from a model with no fast price, as not costed

### Tool Use Nodes

**Category in ComfyUI:** `ERPK/Claude/Tools`

#### Claude Tool Definition
Builds an Anthropic tool definition for use with structured output. Chainable — connect multiple Tool Definition nodes to build a tool list.

**Inputs:**
- `tool_name`: snake_case identifier (e.g. `extract_person`)
- `description`: What the tool does (shown to the model)
- `parameters_json`: JSON Schema for the tool's input parameters
- `previous_tools`: Optional chain from another Tool Definition node

**Outputs:**
- `tools`: Tool definition list (`CLAUDE_TOOLS`)

**Notes:**
- If a chained tool has the same name as a previous one, it replaces the earlier definition
- Invalid JSON in `parameters_json` raises an error at queue time

**Example parameters_json:**
```json
{
  "type": "object",
  "properties": {
    "name": {"type": "string", "description": "Person's full name"},
    "age": {"type": "integer", "description": "Person's age"}
  },
  "required": ["name"]
}
```

#### Claude Structured Output
Gets JSON from Claude that matches your tool's schema. Uses Anthropic's structured outputs (`output_config.format` with the tool's `input_schema` as a JSON Schema), which constrains the reply to the schema. Earlier versions forced tool use, which Sonnet 5.5, Opus 5.5 and Fable 5.1 reject.

**Inputs:**
- `client`: Claude API client (optional)
- `prompt`: What to extract or generate
- `tool`: Tool definition (exactly 1 tool from Tool Definition node)
- `system_prompt`: Optional system prompt
- `temperature`: Ignored. Current Claude models reject it, so it is never sent; kept so saved workflows load
- `max_tokens`: 256-128000 (default 4096; thinking counts toward it)
- `effort`: (model default), low, medium, high, xhigh, max. (model default) leaves the model's own default
- `thinking`: adaptive (default) or off (see [Thinking](#thinking))

**Outputs:**
- `json_output`: The JSON reply (pretty-printed)
- `thinking`: Claude's summarized thinking for this reply; empty when it answered without thinking

**Notes:**
- The `tool` input must contain exactly 1 tool — connecting a chain of multiple tools will raise an error
- The tool's name and description are added to the system prompt so Claude knows what the JSON is for
- Structured outputs require `"additionalProperties": false` on every object. The node adds it where the schema leaves it out and rejects a schema that sets it to anything else
- A reply cut off at `max_tokens` raises an error rather than returning partial JSON
- Empty or whitespace-only prompts are rejected at queue time

**Use Cases:**
- Extract structured data from unstructured text
- Generate structured content (e.g. metadata, tags, classifications)
- Parse and normalize data into a consistent schema
- Schema-matching JSON without regex parsing

## Prompt Enhancement Styles

The Claude Prompt Enhancer supports 51 artistic styles:

**Photography:**
- photorealistic, cinematic, portrait, landscape, street_photography, macro_photography, fashion_photography, architectural

**Digital Art:**
- digital_art, concept_art, low_poly, voxel_art, isometric, pixel_art, glitch_art

**Traditional Art:**
- oil_painting, watercolor, impressionist, expressionist, abstract, minimalist, maximalist

**Historical Periods:**
- baroque, renaissance, rococo, romantic, realism, art_nouveau, art_deco, pop_art

**Fantasy & Sci-Fi:**
- fantasy_art, medieval_fantasy, dark_fantasy, sci_fi, cyberpunk, steampunk, solarpunk, dieselpunk, biopunk, atompunk, retro_futurism

**Anime & Manga:**
- anime, kawaii

**Dark & Atmospheric:**
- gothic, noir, horror, cosmic_horror, surreal

**And more!**

Each style has custom system prompts that guide Claude to generate appropriate descriptions with style-specific elements, lighting, composition, and technical details.

## Cost Optimization

### Prompt Caching
Enabled by default (`enable_caching` on Claude API Client). Each request carries a top-level `cache_control: {"type": "ephemeral"}`, Anthropic's automatic caching: the API caches the longest reusable prompt prefix (system prompt, then messages). With `cache_ttl` set to `1h` it carries `{"type": "ephemeral", "ttl": "1h"}`.

**How it works:**
- The first request writes the prefix to a 5-minute cache, billed at 1.25x the input price, or with `cache_ttl` `1h` to a 1-hour cache, billed at 2x
- A repeat within the cache's lifetime reads it at the cache-read price: 0.1x input on most models, 0.05x on Opus 5.5 and Sonnet 5.5, 0.025x on Fable 5.2 and Fable 5.1
- Prompts below the model's minimum cacheable length are not cached
- Measured 2026-10-01 on Sonnet 5.5: a 7,226-token system prompt sent twice wrote 7,226 cache tokens on the first call and read 7,226 on the second

**Pricing (Claude Sonnet 5.5, per million tokens):**
- Input: $2
- Output: $10
- 5-minute cache write: $2.50
- 1-hour cache write: $4
- Cache read: $0.10

A 1-hour write costs more than a 5-minute one, so it pays off when requests read the same prefix at least twice and the repeats come more than 5 minutes apart. Usage Stats costs each write at the price of the TTL the response reports in `usage.cache_creation`.

### Fast Mode
`speed` on Claude API Client. `fast` sends `speed: "fast"`, which generates output up to 2.5x faster at premium prices:

| Model | Input | Output | Source |
|---|---|---|---|
| Opus 5.5 | $8/1M | $40/1M | measured 2026-12-09 (200, `usage.speed` fast) |
| Fable 5.2 | $16/1M | $80/1M | Anthropic's fast-mode docs; unmeasured, the key used for testing has no Fable access |

Cache reads and writes on a fast response cost the same multiples of the fast input price as at standard speed (Anthropic: caching multipliers apply on top of fast mode pricing). Every other model rejects `speed`, so the node stops with an error naming the model before any request. The check runs on the model each request goes to, so a fast client connected to a Messages node whose `model` widget picks, say, Haiku 5.5 fails there. The node does not offer Opus 5 fast: it needs a beta header, and the key used for testing has a fast-mode limit of 0 on it. `standard` sends no `speed` field.

### Effort
Text Generation, Conversation, Prompt Enhancer, Vision Analysis and Structured Output have an `effort` widget (low, medium, high, xhigh, max). Lower effort spends fewer thinking and output tokens. `(model default)` sends nothing, so each model keeps its own default (high; medium on Opus 5.5 and Haiku 5.5)

### Thinking
The same five nodes have a `thinking` widget after `effort`. `adaptive` (the default) lets Claude decide when and how much to think, steered by effort. `off` answers without thinking first. Each model takes a different setting for that, and the client sends the right one:

| Model | `off` sends | Effort allowed with `off` |
|---|---|---|
| Sonnet 5.5 | `{"type": "between_tools"}` | (model default), low, medium, high |
| Sonnet 5 | `{"type": "disabled"}` | any |
| Opus 5 | `{"type": "disabled"}` | (model default), low, medium, high |
| Haiku 5.5 | `{"type": "disabled"}` | (model default), low, medium, high |
| Opus 5.5, Fable 5.2, Fable 5.1, Fable 5 | always think | none |

A choice outside this table stops the node with an error before any request, so Anthropic bills nothing and nothing runs with thinking quietly back on. Live API calls measured every row except the Fable rows: which `off` setting each model takes, and the rejected efforts xhigh and max, on 2026-11-18; the allowed efforts low, medium and high on 2026-12-09. The Fable rows come from Anthropic's thinking troubleshooting page, unmeasured, because the key used for testing has no Fable access.

### Token Management
- Use Token Counter node to check prompt lengths before generation
- Enable auto-trim in Conversation nodes to stay within context window
- Monitor usage with Usage Stats node

### Model Selection
Every offered model has a 1M-token context window, up to 128K output tokens, adaptive thinking, and rejects temperature/top_p/top_k (the client never sends them).
- **Claude Sonnet 5.5** (default): $2/1M in, $10/1M out - Newest Sonnet, the general-purpose choice; cache reads at 0.05x
- **Claude Sonnet 5**: $2/1M in, $10/1M out - Previous Sonnet
- **Claude Opus 5.5**: $4/1M in, $20/1M out - Highest-capability Opus; cache reads at 0.05x
- **Claude Opus 5**: $5/1M in, $25/1M out - Previous Opus
- **Claude Fable 5.2**: $8/1M in, $40/1M out - For demanding reasoning and long-horizon agentic work, or when Opus 5.5 at higher effort falls short; cache reads at 0.025x; needs an organization with data retention enabled
- **Claude Fable 5.1**: $10/1M in, $50/1M out - Previous Fable; needs data retention too
- **Claude Fable 5**: $10/1M in, $50/1M out - Oldest Fable; needs data retention too
- **Claude Haiku 5.5**: $0.10/1M in, $0.50/1M out - Fastest and cheapest; default effort medium. A prompt over 100,000 tokens (input plus cache reads and writes) bills the whole request at 5x: $0.50 in, $2.50 out. Usage Stats and Token Counter apply this tier

Removed 2026-10-01: claude-opus-4-8, claude-opus-4-7, claude-sonnet-4-6, claude-opus-4-6, claude-haiku-4-5-20251001, claude-sonnet-4-5-20250929. A saved workflow that selects one fails validation until you pick a current model.

## Workflow Examples

### Basic Prompt Enhancement
```
[Claude API Client] → [Claude Prompt Enhancer] → [Your Image Generation Node]
```

### Image Analysis Feedback Loop
```
[Generate Image] → [Claude Vision Analysis] → [Claude Prompt Enhancer] → [Regenerate]
```

### Multi-Turn Conversation
```
[Claude API Client] → [Claude Conversation] → [Claude Conversation] → [Claude Conversation]
                             ↑_____________↓           ↑_____________↓
                           (conversation_history connections)
```

### Structured Data Extraction
```
[Claude API Client] → [Claude Tool Definition] → [Claude Structured Output] → [Use JSON]
```

### Cost-Aware Generation
```
[Claude Token Counter] → [Decide if OK] → [Claude Text Generation]
```

## Troubleshooting

### "No API key found" Error
**Solution:** Set API key via ComfyUI Settings (recommended), config.ini, or node input.
Go to **Settings > ERPK > API Keys** (or right-click canvas > **ERPK Settings**).

### "Rate limit hit" Errors
**Solution:** Reduce request frequency. The SDK retries 429, 5xx and connection errors twice with exponential backoff (honouring `retry-after`) on every path, including streaming and token counting.

### "Claude refused this request (category: X)"
**Cause:** Claude's safety classifiers declined the request (HTTP 200, `stop_reason: refusal`). The category and explanation come from the API's `stop_details`. Every Claude node raises this instead of returning an empty reply; input tokens are still billed.
**Solution:** Rephrase the prompt, or pick another model.

### Nodes not appearing in ComfyUI
**Solution:**
1. Check `ComfyUI/custom_nodes/ERPK/claude/__init__.py` exists
2. Restart ComfyUI completely
3. Check terminal for error messages
4. Verify dependencies installed: `pip list | grep anthropic`

### "data retention enabled" (400) or "model: claude-fable-5" (404)
**Cause:** Fable models (claude-fable-5-2, claude-fable-5-1, claude-fable-5) are only available to organizations with data retention enabled.
**Solution:** Pick another model, or enable data retention for your organization in the Anthropic Console.

### "unexpected keyword argument" TypeError
**Cause:** The installed `anthropic` SDK is older than 2.4.0.
**Solution:** `pip install -U -r claude/requirements.txt` in ComfyUI's Python environment, then restart ComfyUI.

### "Claude's reply was cut off at max_tokens=N"
**Cause:** The reply hit the node's `max_tokens` before it finished. Thinking counts toward `max_tokens`, so at low values it can use the whole budget before any text is written. Every Claude node raises this error instead of passing a cut-off reply downstream; the tokens are still billed and show in Usage Stats.
**Solution:** Raise `max_tokens` on the node, or lower `effort`.
**Note:** Every node accepts `max_tokens` up to 128000. Above 21,333 the `anthropic` SDK refuses a non-streaming request, so the client streams it internally and still returns the complete reply.

### "Context window exceeded" Error
**Solution:**
- Enable `auto_trim` in Conversation nodes
- Use Token Counter to check prompt lengths
- Reduce `max_tokens` parameter
- Start new conversation with `reset_conversation`

### Streaming not working in ComfyUI
**Note:** ComfyUI may not display streaming in real-time. Responses are collected and returned when complete. Set `use_streaming=False` for consistent behavior.

### Image validation errors
**Solution:**
- Max image size: 10 MB of base64 (a PNG of about 7.86 MB); a larger image raises an error naming its size
- Max images per request: 600; more raises an error naming the count
- Max dimensions: 8000x8000px, or 3000x3000px when a request has more than 20 images
- Supported formats: JPEG, PNG, GIF, WebP
- Node auto-resizes images over the dimension limit for its image count

## Technical Details

### Architecture
- **Client Layer**: `claude_api/client.py` - API communication, retry logic, token tracking
- **Utilities**: `claude_api/utils.py` - Token management, image conversion, validation
- **Nodes**: Individual `.py` files for each node type
- **Registration**: `__init__.py` - ComfyUI node registration

### Custom ComfyUI Types
- `CLAUDE_API_CLIENT`: Client instance (passed between nodes)
- `CLAUDE_CONVERSATION`: Conversation state (message history + system prompt)
- `CLAUDE_TOOLS`: List of Anthropic tool definitions (for structured output)

### Context Window
- Every offered model: 1,000,000 tokens
- Auto-trimming in Conversation reserves `max_tokens` + 1,000 tokens for the response and always keeps the 4 most recent messages
- Oldest messages removed first when trimming

### Caching Behavior
- Automatic caching via top-level `cache_control` when `enable_caching` is on
- Cache duration: 5 minutes, or 1 hour with `cache_ttl` `1h`, refreshed on each hit
- Cache reads and writes tracked and costed in Usage Stats

## API Reference

**Anthropic Documentation:** https://docs.anthropic.com/
**Claude Models:** https://docs.anthropic.com/claude/docs/models-overview
**Pricing:** https://anthropic.com/pricing
**API Keys:** https://console.anthropic.com/settings/keys

## License

MIT License

## Support

For issues, questions, or contributions, please visit the repository or contact the maintainers.

**Version:** 2026.12.1
**Last Updated:** May 2026
