---
name: gpt-image
description: "Generate or edit images with GPT Image 2.5 and 2.6 through the packaged CLI. Use for posters, typography, reference edits, inpainting, native GIFs, sprite animation, and image-led websites. Defaults to GPT Image 2.6 Flare."
compatibility: "Requires Python 3.11+ and either `gpt-image` or `uv`. Uses environment or dotenv credentials, or the gateway configured in the Codex user config.toml."
metadata: {"openclaw":{"requires":{"anyBins":["gpt-image","uv"]},"primaryEnv":"OPENAI_API_KEY"}}
---

# gpt-image

Use the packaged CLI for GPT Image 2.5 and 2.6 generation and editing.

## Operating loop

1. **Classify request and resolve model**: `generate`, `edit`, `inpaint`, or `multi-reference`; identify asset type, exact text, aspect ratio, references, safety constraints, and budget/quality. Apply the model-choice rules below before any API call.
2. **Refine only as needed**: preserve the brief. Consult a targeted craft section or task guide only to fill a concrete gap.
3. **Confer when useful**: before costly/ambiguous/high-polish calls, present 1–3 matched directions plus planned size/quality; ask at most one concise question at a time. Skip long discussion for precise “generate now” requests with a resolved model.
4. **Preflight, no side effects**: use existing CLI/skill if present. Check command availability (`command -v gpt-image`), installed tool lists when the tool manager exists, or the runtime’s own skill registry when available. Do not assume a local home path in cloud/hosted runtimes.
5. **No blind setup**: do not reinstall, overwrite skill folders, create/modify `.env`, or write API keys unless the user explicitly requested setup. Global/shared installs are opt-in only.
6. **Execute via CLI only**: call `gpt-image` or `scripts/generate.py` with an explicit `--model`. Do not create a new `generate.py`, SDK wrapper, or ad-hoc script for normal image requests.
7. **Report**: output file path(s), key flags, and one concise refinement suggestion if useful.

Fast path: default 2.6 Flare or an explicit 2.5/2.6 model + precise prompt + “generate now” → preflight and CLI, without a mandatory reference/craft pass. Do not reconfirm an exact valid model.

## Model choice and prompt adaptation

| Choice | API model ID | Suggested use |
|---|---|---|
| 2.6 Flare (default) | `gpt-image-2.6-flare` | Fast generation and editing |
| 2.6 Sunburst | `gpt-image-2.6-sunburst` | Detailed visual work and precise editing |
| 2.5 Flare | `gpt-image-2.5-flare` | Fast general generation and drafts |
| 2.5 Sunburst | `gpt-image-2.5-sunburst` | Precise reference edits and detailed control |

- With no model specified, or a request for “latest” / “Image 2.6”, use `gpt-image-2.6-flare` directly without model confirmation. Unqualified “Flare” / “Sunburst” means the 2.6 variant unless an earlier version was already selected for this task.
- Preserve exact supported IDs, including dated Image 2.5 snapshots, and previously confirmed choices. If the user requests “Image 2.5” without a variant, ask which variant. If the requested ID is unsupported, show the supported choices and ask the user to select one.
- Always pass the resolved ID through `--model`, including the default.
- Keep model confirmation, cost discussion, and API flags separate from the final image prompt. Consult task references when useful. Preserve the user's exact text, intended content, reference identity, and edit invariants; obtain confirmation before material prompt changes.
- Generate one image unless the user requested more. Do not silently switch models, change material prompt content, or run multiple model/prompt variants or comparisons. Ask before additional paid variants. For an authorized same-prompt comparison, keep the prompt, size, and quality identical unless the user asks to vary them.
- Consult `references/models.md` when parameter support or validation status needs checking. On an invalid-model, access/403, quota, or policy failure, report the failure and stop; do not switch models or rewrite the prompt to retry automatically.

## CLI resolution

Use the launcher from a full checkout or the installed CLI.

```bash
# Launcher in the project checkout
uv run --script "$SKILL_DIR/scripts/generate.py" --model MODEL_ID -p "PROMPT"

# Installed CLI on PATH
gpt-image --model MODEL_ID -p "PROMPT"
```

Set `SKILL_DIR` to this skill's directory using the path supplied by the host when available. The launcher uses the repository's `src/gpt_image_cli` first, then looks for the installed Python package or the `gpt-image` executable on PATH. To install the CLI for standalone skill use, run `uv tool install .` from the full checkout when the user requests setup.

## Image to animation or website

Match the deliverable, not just the first image:

- **Native GIF (Image 2.6 only)** uses `--format gif` when the gateway supports native GIF. Set `--frames` (2-16) and `--frame-duration` (20-2000 ms) as needed. Size defaults to `auto` for GIF. Inspect all frames and actual playback. GIF requests exclude masks and compression.
- **Sprite sheet to GIF** is the Image 2.5 workflow. It also works with Image 2.6 when the gateway lacks native GIF. Generate one PNG grid with a fixed camera, scale, anchor and one frame per cell in playback order. Then run `gpt-image animate --sheet sheet.png --columns 4 --rows 2 --duration 160 -f loop.gif --preview player.html`, matching the row and column counts to the actual grid. The command slices the existing frames and assembles the GIF locally without an API key. `--ping-pong`, `--margin`, `--gutter` and `--count` handle playback and spacing. Inspect alpha, every cell, loop seam and jitter.
- **Image-led website**: generate visual assets, then build real HTML/CSS/JS around them. Keep controls and readable interface text in HTML. Test clicks, pause/reduced-motion behaviour, mobile layout and asset paths. A screenshot is not a working website.

Use `references/models.md`, `gpt-image --help`, and `gpt-image animate --help` for supported options.

## Key and cost rules

- The CLI reads `OPENAI_API_KEY` and `OPENAI_BASE_URL` from the process environment, then `.env` in the current working directory, then `~/.env`. For a gateway, use its API base URL (including `/v1` if that is its prefix) and a key issued by that gateway. The gateway must support the selected image model and endpoint. API calls may incur charges.
- If host/runtime has native platform-managed image generation and the user wants that path, use the host tool instead of this CLI.
- When both variables are absent, the CLI reads `base_url` and `experimental_bearer_token` together from the provider selected in `~/.codex/config.toml` (or `$CODEX_HOME/config.toml`). Let the CLI resolve credentials without opening or printing the file. The gateway must support the image endpoint and selected image model.
- If credential resolution fails, report the CLI error. If the user wants to avoid local credentials, skip the CLI and use host-native generation only when requested.
- Never print secret values.

## Flags

| Flag | Values | Use |
|---|---|---|
| `-p, --prompt` | string | Required prompt/edit instruction |
| `-f, --file` | path | Output path; auto-named if omitted |
| `-i, --image` | repeatable path | Use edits endpoint; supports multiple references |
| `-m, --mask` | PNG path | Inpaint with alpha mask; requires `-i` |
| `--model` | ID from the model table or a dated 2.5 snapshot | Default 2.6 Flare; agent passes the resolved ID explicitly |
| `--size` | `1k`, `2k`, `4k`, `portrait`, `landscape`, `square`, `wide`, `tall`, or literal | Canvas size |
| `--quality` | `auto`, `low`, `medium`, `high`, `xhigh`, `max` | Cost/quality dial; check model-specific limits |
| `-n, --n` | integer | Number of images |
| `--background` | `auto`, `opaque`, `transparent` | Transparency requires PNG or WebP |
| `--input-fidelity` | `low`, `high`; omitted by default | Edit-only; explicit 2.5/2.6 values are forwarded to the API, not assumed supported |
| `--moderation` | `auto`, `low` | Generation moderation setting |
| `--format` | `png`, `jpeg`, `webp`, `gif` | GIF uses 2.6; default remains PNG |
| `--frames` / `--frame-duration` | 2-16 / 20-2000 ms | Native GIF only; API defaults 9 / 200 |
| `--compression` | `0-100` | JPEG/WebP compression |
| `--user` | string | Optional end-user identifier |

Quality starting points (not guarantees; keep the user's agreed setting). For 2.5/2.6, these take precedence over fixed quality advice in older craft references:
- `low`: cheap drafts and broad exploration; multiple variants require user authorization.
- `medium`: normal exploration, style probing, balanced cost.
- `high`: CLI default and a candidate for final assets, dense text, diagrams and UI. On 2.5/2.6, evaluate against the task requirements; do not assume `medium` fails or a higher setting always wins.
- `xhigh` / `max`: 2.5/2.6 options for higher-quality work; discuss the cost trade-off before increasing an already agreed quality. Do not use them automatically for budget-conscious requests.

Size policy:
- default/social square: `1k` / `1024x1024`
- poster/mobile/beauty: `portrait`
- landscape/gameplay/photo: `landscape`
- print/paper figure: `2k`
- widescreen hero: `4k`
- vertical story/banner: `tall`

## Endpoint routing

| Mode | Trigger | Endpoint |
|---|---|---|
| Text-to-image | no `-i` | `/v1/images/generations` |
| Reference edit | one or more `-i` | `/v1/images/edits` |
| Inpaint | `-i` + `-m` | `/v1/images/edits` with mask |

Surface API errors verbatim enough for debugging; exit codes: `0` success, `1` API/refusal, `2` bad args/missing key.

## Reference loading

Use the same task guides for Image 2.5 and 2.6. For a precise brief, go straight to preflight. Otherwise, open the guide that fits the task.

- `references/generation.md` covers photos, products and illustration.
- `references/layout-and-text.md` covers exact text, UI, diagrams and panels.
- `references/editing.md` covers reference images, masks, translation and preservation.
- `references/craft.md` gives detailed techniques for refining a prompt. Read the relevant section.
- `references/models.md` lists exact model IDs, API parameters and validation status. Use it for model-specific settings. The task guides label official 2.5 examples by version.

## Verification

- Before API call: check the resolved model and explicit `--model`, endpoint mode, size, quality, output path, and required reference/mask files. Omit `--input-fidelity` unless explicitly needed; do not assume 2.5/2.6 always uses or accepts `high`.
- After CLI call: report path(s) printed by the CLI and surface stderr on failure.
- For edits/inpaints: verify `-i` paths exist; verify `-m` exists when used.
