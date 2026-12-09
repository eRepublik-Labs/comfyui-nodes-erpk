<!-- ABOUTME: Help documentation for the Gemini Chat ComfyUI node. -->
<!-- ABOUTME: Multi-turn conversation with Gemini, preserving message history across nodes. -->

# Gemini Chat

Multi-turn conversation with Gemini that preserves message history. Chain multiple Chat nodes together to build conversations.

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| prompt | String | "" | Your message in the conversation |
| client | GEMINI_API_CLIENT | - | Gemini API client (optional if API key is configured in Settings) |
| model | Combo | gemini-4-hydrogen | Model to use: gemini-4-hydrogen, gemini-4-neon, gemini-4-carbon, gemini-4-argon (deprecated, served by 4 Carbon starting 2026-12-15), gemini-3.1-pro-preview, gemini-3.8-flash, gemini-3.7-flash (deprecated, served by 3.8 Flash), gemini-3.6-flash, gemini-3.5-flash (deprecated, served by 3.6 Flash), gemini-3.5-flash-lite (optional) |
| chat_session | GEMINI_CHAT_SESSION | - | Previous chat session from another Chat node (optional) |
| reset_conversation | Boolean | false | Start a new conversation, discarding history (optional) |
| temperature | Float | 0.7 | Creativity level, 0.0-2.0 Ignored by Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon (optional) |
| max_tokens | Int | 8192 | Maximum response length, 256-65536. Google recommends at least 32768 for Gemini 4 Argon and 4 Carbon, and 65536 for 4 Hydrogen. Thinking counts toward it, and a reply cut off at the limit raises an error rather than returning partial text (optional) |
| top_p | Float | 0.95 | Nucleus sampling threshold, 0.0=disabled. Ignored by Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon (optional) |
| top_k | Int | 40 | Top-k sampling limit, 0=disabled. Ignored by Gemini 4 Argon, 4 Carbon, 4 Hydrogen and 4 Neon (optional) |
| stop_sequences | String | "" | Stop generation at these sequences, one per line, max 5 (optional) |
| response_mime_type | Combo | default | Output format: default, text/plain, or application/json (optional) |
| response_schema | String | "" | JSON schema for structured output, used with application/json (optional) |
| thinking_level | Combo | none | Reasoning depth: none, minimal, low, medium, high, xhigh. none sends no setting, so the model thinks at its own default level (it does not turn thinking off). The node raises minimal to low on 4 Neon, 4 Carbon, 4 Hydrogen, 4 Argon, 3.1 Pro Preview, 3.7 Flash and 3.8 Flash, which reject it. Only 4 Hydrogen and 4 Neon take xhigh; every other model gets high. A continued conversation applies these rules to the model it started on (optional) |

## Output

| Output | Type | Description |
|--------|------|-------------|
| response | String | Chat response text |
| chat_session | GEMINI_CHAT_SESSION | Updated session to connect to the next Chat node |

## Notes

- Connect the chat_session output to the next Chat node's chat_session input to continue the conversation
- Use reset_conversation to start fresh while keeping the same client configuration
- Each turn sends the system instruction and safety settings of the client connected to that Chat node. When chaining Chat nodes, connect the configured client to every one of them
- A new session is automatically created if no chat_session input is provided
- Supports JSON mode for structured responses within conversations
