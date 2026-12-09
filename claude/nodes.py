# ABOUTME: ComfyUI V3 nodes for Claude API client initialization and usage statistics.
# ABOUTME: ClaudeAPIClient creates the client; ClaudeUsageStats displays token/cost info.

from comfy_api.latest import IO

from .models import (
    CACHE_TTL_OPTIONS,
    DEFAULT_CACHE_TTL,
    DEFAULT_TEXT_MODEL,
    SPEED_OPTIONS,
    STANDARD_SPEED,
    TEXT_MODELS,
)


class ClaudeAPIClient(IO.ComfyNode):
    """Initializes and provides a Claude API client for use by other nodes."""

    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="ClaudeAPIClient",
            display_name="Claude API Client",
            category="ERPK/Claude",
            description="Initialize a Claude API client with model and settings.",
            inputs=[
                IO.Combo.Input(
                    "model",
                    options=TEXT_MODELS,
                    default=DEFAULT_TEXT_MODEL,
                    tooltip="Claude model to use. Sonnet 5.5 (default) offers the best balance of performance and cost; Fable 5.2 is for demanding reasoning and long-horizon agentic work, or when Opus 5.5 at higher effort falls short; Opus 5.5 suits long-running agentic coding and knowledge work; Haiku 5.5 is the fastest and cheapest. Fable access depends on your organization's data-retention settings.",
                ),
                IO.String.Input(
                    "api_key",
                    default="",
                    optional=True,
                    tooltip=("Anthropic API key. A key saved in Settings > ERPK > API Keys stays private and takes "
                             "priority over this field; with neither, claude/config.ini is read. "
                             "A key typed here is visible to every user of this ComfyUI: it is saved in the workflow, "
                             "the queue history and image metadata."),
                ),
                IO.Boolean.Input(
                    "enable_streaming",
                    default=False,
                    optional=True,
                    tooltip="Enable streaming responses. Note: ComfyUI may not display streaming in real-time.",
                ),
                IO.Boolean.Input(
                    "enable_caching",
                    default=True,
                    optional=True,
                    tooltip="Send automatic prompt caching. A repeated prompt prefix above the model's minimum length is billed at the cache-read price (0.1x input on most models) after a first call billed at 1.25x (cache_ttl 5m) or 2x (cache_ttl 1h).",
                ),
                IO.Combo.Input(
                    "speed",
                    options=SPEED_OPTIONS,
                    default=STANDARD_SPEED,
                    optional=True,
                    tooltip="fast generates output up to 2.5x faster at premium prices (Opus 5.5 $8/$40, Fable 5.2 $16/$80 per million input/output tokens). Only Opus 5.5 and Fable 5.2 offer it; with any other model, including a Messages node's model override, the node stops with an error before sending.",
                ),
                IO.Combo.Input(
                    "cache_ttl",
                    options=CACHE_TTL_OPTIONS,
                    default=DEFAULT_CACHE_TTL,
                    optional=True,
                    tooltip="How long a prompt-cache write lasts. 5m writes at 1.25x the input price; 1h writes at 2x and keeps the prefix for an hour, which pays off from the second cache read. No effect with enable_caching off.",
                ),
            ],
            outputs=[
                IO.Custom("CLAUDE_API_CLIENT").Output("client"),
            ],
        )

    @classmethod
    def fingerprint_inputs(cls, **kwargs):
        """The cache token of the key execute resolves: the output is reused
        only for a prompt that resolves the same key."""
        from ..key_store import cache_token
        from .claude_api.client import ClaudeClient

        return cache_token(lambda: ClaudeClient._resolve_api_key(kwargs.get("api_key")))

    @classmethod
    def execute(cls, **kwargs) -> IO.NodeOutput:
        from .claude_api.client import ClaudeClient

        model = kwargs.get("model", DEFAULT_TEXT_MODEL)
        api_key = kwargs.get("api_key", "")
        enable_streaming = kwargs.get("enable_streaming", False)
        enable_caching = kwargs.get("enable_caching", True)
        speed = kwargs.get("speed", STANDARD_SPEED)
        cache_ttl = kwargs.get("cache_ttl", DEFAULT_CACHE_TTL)

        try:
            client = ClaudeClient(
                api_key=api_key if api_key.strip() else None,
                model=model,
                enable_streaming=enable_streaming,
                enable_caching=enable_caching,
                speed=speed,
                cache_ttl=cache_ttl,
            )

            print(f"[Claude] Client initialized with model: {model}")
            print(f"[Claude] Streaming: {'enabled' if enable_streaming else 'disabled'}")
            print(f"[Claude] Caching: {f'enabled, {cache_ttl} TTL' if enable_caching else 'disabled'}")
            print(f"[Claude] Speed: {speed}")

            return IO.NodeOutput(client)

        except Exception as e:
            error_msg = f"Failed to create Claude client: {str(e)}"
            print(f"[Claude] Error: {error_msg}")
            raise ValueError(error_msg)


class ClaudeUsageStats(IO.ComfyNode):
    """Displays token usage and cost statistics for a Claude client."""

    @classmethod
    def define_schema(cls):
        return IO.Schema(
            node_id="ClaudeUsageStats",
            display_name="Claude Usage Stats",
            category="ERPK/Claude",
            description="Display token usage and cost statistics for a Claude client.",
            is_output_node=True,
            inputs=[
                IO.Custom("CLAUDE_API_CLIENT").Input(
                    "client",
                    tooltip="Claude API client",
                ),
                IO.Boolean.Input(
                    "reset_stats",
                    default=False,
                    optional=True,
                    tooltip="Reset usage statistics after displaying",
                ),
            ],
            outputs=[
                IO.String.Output("stats"),
            ],
        )

    @classmethod
    def execute(cls, **kwargs) -> IO.NodeOutput:
        client = kwargs.get("client")
        reset_stats = kwargs.get("reset_stats", False)

        try:
            stats = client.get_usage_stats()

            stats_str = f"""Claude API Usage Statistics:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Token Usage:
  Input Tokens:           {stats['input_tokens']:,}
  Output Tokens:          {stats['output_tokens']:,}
  Cache Read Tokens:      {stats['cache_read_tokens']:,}
  Cache Creation Tokens:  {stats['cache_creation_tokens']:,}

Cost (USD, priced per answering model):
  Input Cost:       ${stats['input_cost_usd']:.4f}
  Output Cost:      ${stats['output_cost_usd']:.4f}
  Cache Read Cost:  ${stats['cache_read_cost_usd']:.4f}
  Cache Write Cost: ${stats['cache_write_cost_usd']:.4f}
  Cache Savings:    ${stats['cache_savings_usd']:.4f}
  ─────────────────────────────────
  Total Cost:       ${stats['total_cost_usd']:.4f}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
            if stats["unpriced_models"]:
                stats_str += f"\nNot costed (no price in pricing.json): {', '.join(stats['unpriced_models'])}"

            print(f"\n{stats_str}\n")

            if reset_stats:
                client.reset_usage_stats()
                print("[Claude] Usage statistics reset")

            return IO.NodeOutput(stats_str)

        except Exception as e:
            error_msg = f"Failed to get usage stats: {str(e)}"
            print(f"[Claude] Error: {error_msg}")
            return IO.NodeOutput(error_msg)
