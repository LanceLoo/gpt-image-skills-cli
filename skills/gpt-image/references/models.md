# GPT Image model selection and API notes

Model IDs, CLI flags, and upstream validation records for GPT Image 2.5 and 2.6.
Confirm model and parameter availability with your gateway. The [Skill's reference
section](../SKILL.md#reference-loading) lists the task guides.

## Default and explicit model selection

| Choice | Exact API model ID | Typical use |
|---|---|---|
| 2.6 Flare (default) | `gpt-image-2.6-flare` | Fast generation and editing |
| 2.6 Sunburst | `gpt-image-2.6-sunburst` | Detailed visual work and precise editing |
| 2.5 Flare | `gpt-image-2.5-flare` | Fast, everyday generation |
| 2.5 Sunburst | `gpt-image-2.5-sunburst` | Precise edits and detail-sensitive work |

The CLI also accepts dated 2.5 variants, such as `gpt-image-2.5-flare-2026-09-08`,
if the gateway offers them. Select an exact ID from the table or a dated 2.5 variant.

Use 2.6 Flare when no model is specified or the user requests “latest” / “Image
2.6”. No confirmation is needed for that default. Preserve explicit model IDs
and previously selected models. Unqualified Flare/Sunburst means the 2.6 variant
unless this task already selected another version. Clarify an ambiguous “Image 2.5”
request or typo. Always pass the resolved ID explicitly with `--model`.

Do not change models after permission, quota, or policy errors.
The CLI disables automatic SDK retries; report errors rather than
silently repeating potentially billable requests.

## Parameters

Both model families use `/v1/images/generations` and `/v1/images/edits`.

| Parameter | Contract |
|---|---|
| `quality` | `auto`, `low`, `medium`, `high`, `xhigh`, `max`. CLI default is `high`. |
| `size` | `auto`, a CLI shortcut, or `WIDTHxHEIGHT`; see limits below. |
| `background` | `auto`, `opaque`, `transparent`. Transparency requires `png` or `webp`, not `jpeg`. |
| `output_format` | `png` (default), `jpeg`, `webp`; 2.6 also `gif` in this CLI. |
| `output_compression` | Integer 0–100 for JPEG/WebP. Do not request compression for PNG. |
| `n` | 1–10; default 1. More images require the user's authorization. |
| `user` | Optional end-user identifier, forwarded unchanged. |
| `moderation` | `auto` or `low`; this CLI exposes it for generation only. Existing CLI default remains `low`. |
| `input_fidelity` | Edits only, omitted by default. See the qualification below. |

For Image 2.5, both edges must be positive multiples of 16 and at most
3840 pixels, the long/short ratio at most 3:1, and total pixels between 655,360
and 8,294,400 inclusive. Above 2560×1440 is experimental. A size shortcut controls
the actual request; saying “4K” inside a prompt does not set the API dimensions.

For 2.6, the official reference confirms standard sizes `1024x1024`,
`1536x1024` and `1024x1536`. Its custom-size limits are not yet explicitly
listed in the fetched reference; the CLI forwards custom sizes for API-side
validation rather than imposing the older models' limits.

For references, repeat `-i`; for a mask, use `-i` plus `-m`. Validate the actual
input image and mask requirements before a live call. The CLI checks file
existence; that alone does not prove valid format, alpha channel, or size.

### Parameters requiring care

- **Input fidelity:** the CLI forwards explicit `low` or `high` on edits. Leave
  the flag unset unless your gateway confirms support for the selected model.
- **Edit moderation:** the generic HTTP reference lists it, but the Python
  edit signature used here does not. Do not add it to edits merely because the
  generation method accepts it.
- **Cost:** equal per-token rates do not imply equal per-image cost. Compare
  returned usage for the selected model, size, and quality. Do not promise a
  fixed multiplier per quality level or assume Flare is always cheaper.
- **Output:** save `data[].b64_json`; a successful response is not proof that
  text, identity, or layout is correct. Check the actual image. Do not add
  `response_format` for GPT Image models.

## Validation boundary

Offline tests cover request serialization for both model families, endpoint routing,
output saving, and errors without model fallback. They use in-process HTTP responses.
The live records below come from the upstream project. Gateway access and output
quality depend on the selected model, settings and deployment.

- **2.6 Flare**: four generations, four single-reference edits and a native
  9-frame GIF edit on 2026-11-09. See the [upstream sample record](https://github.com/wuyoscar/gpt_image_2_skill/blob/main/docs/image-2.6-samples.md).
- **2.5 Sunburst**: three generations and two single-reference edits on 2026-09-09,
  all with `quality=high` and PNG output. See the [upstream samples and settings](https://github.com/wuyoscar/gpt_image_2_skill/blob/main/docs/sunburst-samples.md).

### GIF output

For 2.6, the native GIF request accepts `--frames` (2–16) and
`--frame-duration` (20–2000 ms). It defaults to `size=auto` and rejects masks
and compression. Frame sizes must be multiples of 16. The API checks the pixel budget.

For 2.5, generate a PNG sprite sheet and assemble it with `gpt-image animate`.
The same local command handles 2.6 stills. See the [upstream animation notes](https://github.com/wuyoscar/gpt_image_2_skill/blob/main/docs/creative-workflows.md).

## Official sources

- [2.6 Flare model](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare)
- [2.6 Sunburst model](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst)

- [Flare model](https://developers.openai.com/api/docs/models/gpt-image-2.5-flare)
- [Sunburst model](https://developers.openai.com/api/docs/models/gpt-image-2.5-sunburst)
- [Image generation guide](https://developers.openai.com/api/docs/guides/image-generation)
- [Python generation reference](https://developers.openai.com/api/reference/python/resources/images/methods/generate)
- [Python edit reference](https://developers.openai.com/api/reference/python/resources/images/methods/edit)
- [Image prompting guide](https://developers.openai.com/api/docs/guides/image-prompting)
