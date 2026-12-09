<!-- ABOUTME: Help documentation for the Claude API Client ComfyUI node. -->
<!-- ABOUTME: Initializes a Claude API client with model selection and settings. -->

# Claude API Client

Initializes a Claude API client for use by other nodes. Optional if your API key is configured in ComfyUI Settings — generation nodes can create their own client automatically.

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| model | Combo | claude-sonnet-5-5 | Claude model to use. Options: claude-sonnet-5-5, claude-sonnet-5, claude-opus-5-5, claude-opus-5, claude-fable-5-2, claude-fable-5-1, claude-fable-5, claude-haiku-5-5 |
| api_key | String | (empty) | Anthropic API key (optional). A key saved in Settings > ERPK > API Keys stays private and takes priority; with neither, `claude/config.ini` is read. A key typed here is visible to every user of this ComfyUI: it is saved in the workflow, the queue history and image metadata. |
| enable_streaming | Boolean | False | Enable streaming responses (optional). ComfyUI may not display streaming in real-time |
| enable_caching | Boolean | True | Send automatic prompt caching (optional). The first call writes the prompt prefix at 1.25x the input price, or 2x with `cache_ttl` `1h`; repeats within the cache's lifetime (5 minutes, or 1 hour) read it at the cache-read price (0.1x input on most models). Prompts below the model's minimum cacheable length are not cached |
| speed | Combo | standard | `standard` or `fast` (optional). fast generates output up to 2.5x faster at premium prices (Opus 5.5 $8/$40 and Fable 5.2 $16/$80 per million input/output tokens). Only those two models offer it; with any other model, including a Messages node's model override, the node stops with an error before sending |
| cache_ttl | Combo | 5m | `5m` or `1h` (optional): how long a prompt-cache write lasts. A `5m` write costs 1.25x the input price, a `1h` write 2x, which pays off from the second cache read. No effect with enable_caching off |

## Output

| Output | Type | Description |
|--------|------|-------------|
| client | CLAUDE_API_CLIENT | Configured Claude API client instance |

## Notes

- API key resolution order: ComfyUI Settings > node widget > config.ini
- Sonnet 5.5 is the default general-purpose model; Fable 5.2 is for demanding reasoning and long-horizon agentic work, or when Opus 5.5 at higher effort falls short; Opus 5.5 suits long-running agentic coding and knowledge work; Haiku 5.5 is the fastest and cheapest
- Every offered model uses adaptive thinking and rejects temperature/top_p/top_k, so the client never sends them
- Fable 5, Fable 5.1 and Fable 5.2 need an organization with data retention enabled; other organizations get a 404 or a "data retention" 400
- enable_caching defaults to on; Usage Stats shows the cache reads and writes it produced, each write costed at its TTL's price
- A live call measured fast mode on Opus 5.5; for Fable 5.2 it comes from Anthropic's docs, because the key used for testing has no Fable access. The node does not offer Opus 5 fast: it needs a beta header and Anthropic grants its fast mode by request
- Requires anthropic>=2.4.0
