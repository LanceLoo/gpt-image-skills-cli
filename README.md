# GPT Image Skills & CLI

如果你的 Codex 通过第三方网关使用聊天模型，只要该网关也提供兼容 OpenAI Images API 的图像接口，就可以用本项目复用 Codex 的网关配置来生图和修图。CLI 支持 Image 2.5 和 2.6 的 Flare 与 Sunburst，默认使用 `gpt-image-2.6-flare`，实际可用的模型由网关决定。

## 包含内容

- `gpt-image` CLI 支持文生图、参考图编辑和蒙版编辑。网关支持原生 GIF 时，Image 2.6 可直接生成 GIF。使用 Image 2.5 时，先生成一张每格一帧的 PNG 网格图，再用 `gpt-image animate` 本地切格并合成 GIF。
- [gpt-image Skill](skills/gpt-image/SKILL.md) 指导编码助手通过 CLI 生成和编辑图片。
- [get-prompt-from-image Skill](skills/get-prompt-from-image/SKILL.md) 指导编码助手通过视觉能力从参考图提炼提示词。

## 本地运行

准备 Python 3.11 或更高版本和 `uv`。在仓库根目录运行以下命令可查看参数，无需密钥。

```sh
uv run --script ./skills/gpt-image/scripts/generate.py --help
```

网关配置就绪后，运行以下命令生成一张人像。`-f` 指定输出文件，CLI 会自动创建父目录。此命令会调用网关，费用取决于你的服务。

```sh
uv run --script ./skills/gpt-image/scripts/generate.py -p "自然窗光下的半身人像，暖色背景" --size portrait -f "./outputs/portrait.png"
```

## 网关配置

如果 Codex 已配置支持 Images API 的网关，可以直接运行 CLI。它会优先从进程环境、当前目录 `.env`、用户主目录 `.env` 读取 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL`。当两项都未设置时，CLI 从 `~/.codex/config.toml` 读取网关配置。设置了 `CODEX_HOME` 时，改用该目录下的 `config.toml`。

CLI 根据文件里的 `model_provider` 选择对应的 `[model_providers.<名称>]`，将同一节的 `base_url` 和 `experimental_bearer_token` 用作图像服务地址和密钥。如果文件用 `profile` 选择了 `[profiles.<名称>]`，其中的 `model_provider` 优先。Codex 的聊天模型与 CLI 的生图模型分别选择，生图时可用 `--model` 指定网关提供的图像模型。

如果想给生图单独指定网关，可复制 [.env.example](.env.example) 为 `.env`，填写该网关的地址（含 `/v1` 等所需前缀）和密钥。只设置 `OPENAI_BASE_URL` 时还需提供对应的 `OPENAI_API_KEY`，以免将 Codex 令牌发往另一个地址。

## 上游与许可

本项目基于 [wuyoscar/gpt_image_2_skill v0.3.0](https://github.com/wuyoscar/gpt_image_2_skill) 的 CLI 和 Skill 改编。上游版权声明和 MIT 许可见 [LICENSE](LICENSE)。
