# GPT-Image-Gateway

面向 Codex 等编码助手的 GPT Image 工具。Python CLI 可以连接提供 OpenAI Images API 的网关，例如启用了生图接口的 Sub2API。

## 包含内容

- `gpt-image` CLI 支持文生图、参考图编辑、蒙版编辑和本地拼帧动画。
- [gpt-image Skill](skills/gpt-image/SKILL.md) 指导编码助手通过 CLI 生成和编辑图片。
- [get-prompt-from-image Skill](skills/get-prompt-from-image/SKILL.md) 指导编码助手通过视觉能力从参考图提炼提示词。

## 本地运行

使用 Python 3.11 或更高版本和 uv。在仓库根目录查看 CLI 参数。

```sh
uv run --script ./skills/gpt-image/scripts/generate.py --help
```

接入网关时，在运行 CLI 的环境中设置 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL`，也可以将两项放在工作目录的 `.env`。例如，网关的 API 路径以 `/v1` 开头时，Base URL 填 `https://gateway.example.com/v1`。调用时可用 `--model` 选择该网关支持的生图模型。

## 上游与许可

本项目基于 [wuyoscar/gpt_image_2_skill v0.3.0](https://github.com/wuyoscar/gpt_image_2_skill) 的 CLI 和 Skill 改编。上游版权声明和 MIT 许可见 [LICENSE](LICENSE)。
