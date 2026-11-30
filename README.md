# GPT Image Skills & CLI

本项目为 Codex 等编码助手提供两份 Skill，用于生图、修图和看图反推提示词。配套的 Python CLI 调用 OpenAI Images API 或兼容服务（如 Sub2API），支持 Image 2.5 和 2.6 的 Flare 与 Sunburst，默认使用 `gpt-image-2.6-flare`。

## 包含内容

- `gpt-image` CLI 支持文生图、参考图编辑和蒙版编辑。网关支持原生 GIF 时，Image 2.6 可直接生成 GIF。使用 Image 2.5 时，先生成一张每格一帧的 PNG 网格图，再用 `gpt-image animate` 本地切格并合成 GIF。
- [gpt-image Skill](skills/gpt-image/SKILL.md) 指导编码助手通过 CLI 生成和编辑图片。
- [get-prompt-from-image Skill](skills/get-prompt-from-image/SKILL.md) 指导编码助手通过视觉能力从参考图提炼提示词。

## 本地运行

使用 Python 3.11 或更高版本和 uv。在仓库根目录查看 CLI 参数。

```sh
uv run --script ./skills/gpt-image/scripts/generate.py --help
```

首次配置时，在仓库根目录将 [.env.example](.env.example) 复制为 `.env`。将 `OPENAI_BASE_URL` 设为所用 API 服务的 Base URL，包含服务要求的路径前缀（例如 `/v1`），并在 `OPENAI_API_KEY` 中填写该服务提供的 API Key。然后从该目录运行 CLI。

也可以直接在运行 CLI 的环境中设置这两个变量。进程环境变量优先于 `.env`，本地 `.env` 已被 Git 忽略。调用时可用 `--model` 选择 API 服务支持的生图模型。

## 上游与许可

本项目基于 [wuyoscar/gpt_image_2_skill v0.3.0](https://github.com/wuyoscar/gpt_image_2_skill) 的 CLI 和 Skill 改编。上游版权声明和 MIT 许可见 [LICENSE](LICENSE)。
