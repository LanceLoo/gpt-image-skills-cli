#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "openai>=2.32.0",
#     "python-dotenv>=1.0",
#     "Pillow>=12.0",
# ]
# ///
"""CLI for GPT Image 2.5 and 2.6 through an OpenAI-compatible endpoint.

Mirrors the two official endpoints from the OpenAI cookbook using the official
`openai` Python SDK:

    client.images.generate(...)   — text → image          (no  -i)
    client.images.edit(...)       — text + image(s) → image (with -i; mask via -m)

Common generation and editing parameters are exposed as flags. Reads OPENAI_API_KEY from
process env, then .env, then ~/.env. Falls back to the Codex user gateway. Writes the
returned PNG/JPEG/WebP/GIF bytes to disk and prints the output path(s) on stdout.

Exit codes: 0 success, 1 API error, 2 bad args.

Examples:
    # Basic generate, auto filename, 1K square
    gpt-image -p "a cat astronaut on the moon"

    # Named output, portrait 2K, high quality
    gpt-image -p "Chinese tea poster" -f poster.png --size 2k --quality high

    # Edit existing image (colorize, restyle, translate text, etc.)
    gpt-image -p "colorize this manga page" -i page.jpg -f colored.png

    # Multi-reference edit (outfit transfer, pet + brand, etc.)
    gpt-image -p "77 × KFC collab poster" -i cat.png -i kfc_logo.png -f collab.png

    # Alpha-channel inpaint (mask opaque = keep, transparent = regenerate)
    gpt-image -p "replace sky with aurora" -i photo.jpg -m sky_mask.png -f aurora.png

    # Grid of 4, opaque background, webp
    gpt-image -p "isometric chair, minimalist" -n 4 --background opaque --format webp

    # Skill launcher (same implementation, installed skill-folder path)
    uv run "$SKILL_DIR/scripts/generate.py" -p "a cat astronaut on the moon"
"""
from __future__ import annotations

import argparse
import base64
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import APIError, OpenAI

if __package__:
    from .codex_config import read_gateway
else:  # Direct PEP 723 script invocation.
    from codex_config import read_gateway


def _load_env_chain() -> None:
    """Resolve OPENAI_API_KEY without overriding runtime-provided env.

    Order: process env → ./.env → ~/.env. Existing process env wins so
    hosted agents or explicit shell exports are not replaced by local files.
    """
    load_dotenv(Path.cwd() / ".env", override=False)
    load_dotenv(Path.home() / ".env", override=False)


SIZE_SHORTCUTS: dict[str, str] = {
    "1k": "1024x1024",
    "2k": "2048x2048",
    "4k": "3840x2160",
    "portrait": "1024x1536",
    "landscape": "1536x1024",
    "square": "1024x1024",
    "wide": "2048x1152",
    "tall": "2160x3840",
}

DEFAULT_MODEL = "gpt-image-2.6-flare"
IMAGE26_MODELS = (DEFAULT_MODEL, "gpt-image-2.6-sunburst")
IMAGE25_MODELS = ("gpt-image-2.5-flare", "gpt-image-2.5-sunburst")
DEFAULT_SIZE = "1024x1024"
DEFAULT_MODERATION = "low"


def slugify(text: str, max_len: int = 30) -> str:
    s = re.sub(r"[^\w\s-]", "", text.lower()).strip()
    s = re.sub(r"[-\s]+", "-", s)[:max_len]
    return s or "image"


def default_output_path(prompt: str, extension: str) -> Path:
    cwd = Path.cwd()
    target_dir = cwd / "fig" if (cwd / "fig").is_dir() else cwd
    stamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    return target_dir / f"{stamp}-{slugify(prompt)}.{extension}"


def resolve_size(value: str) -> str:
    return SIZE_SHORTCUTS.get(value.lower(), value)


def parse_args() -> argparse.Namespace:
    supported_models = (*IMAGE26_MODELS, *IMAGE25_MODELS)
    model_help = "\n".join(f"  {model}" for model in supported_models)
    p = argparse.ArgumentParser(
        prog="gpt-image",
        description="Generate or edit images with GPT Image 2.5 and 2.6.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            f"Supported model IDs:\n{model_help}\n"
            "Dated Image 2.5 snapshots are also accepted.\n\n"
            "Local animation: gpt-image animate --help (sprite sheet to GIF and HTML preview)."
        ),
    )
    from importlib.metadata import PackageNotFoundError, version
    try:
        package_version = version("gpt-image-cli")
    except PackageNotFoundError:
        package_version = "uninstalled source"
    p.add_argument("--version", action="version", version=f"gpt-image-cli {package_version}")
    p.add_argument("-p", "--prompt", required=True, help="Text prompt / edit instruction.")
    p.add_argument(
        "-f", "--file",
        help="Output path. Auto-generated as YYYY-MM-DD-HH-MM-SS-<slug>.<ext> if omitted "
             "(written to ./fig/ if that dir exists, else ./).",
    )
    p.add_argument(
        "-i", "--image", action="append", type=Path, default=None,
        help="Reference image path. Repeat flag for multi-reference edits. "
             "Presence of any -i switches endpoint to client.images.edit().",
    )
    p.add_argument(
        "-m", "--mask", type=Path, default=None,
        help="Alpha-channel PNG mask (opaque = preserved, transparent = regenerated). "
             "Edits endpoint only; requires -i.",
    )
    p.add_argument(
        "--model", default=DEFAULT_MODEL,
        help=f"Model ID. Default {DEFAULT_MODEL}. See the supported IDs below.",
    )
    p.add_argument(
        "--size", default=None,
        help="Image size. Accepts literals (1024x1024, 1536x1024, 2048x2048, 3840x2160, "
             "model-supported WIDTHxHEIGHT) or shortcuts "
             "(1k, 2k, 4k, portrait, landscape, square, wide, tall). Default 1024x1024; GIF defaults to auto.",
    )
    p.add_argument(
        "--quality", default="high", choices=["auto", "low", "medium", "high", "xhigh", "max"],
        help="Rendering fidelity / budget knob. Default high. "
             "Use low for cheap drafts, medium for normal exploration, high for final text-heavy or shipping-facing assets.",
    )
    p.add_argument("-n", "--n", type=int, default=1, help="Number of images to return. Default 1.")
    p.add_argument(
        "--background", default=None, choices=["auto", "opaque", "transparent"],
        help="`transparent` requires png or webp. Default API-side auto.",
    )
    p.add_argument(
        "--moderation", default=DEFAULT_MODERATION, choices=["auto", "low"],
        help="Generations only. Default low. Use `auto` if you want the stricter API-side default.",
    )
    p.add_argument(
        "--input-fidelity", dest="input_fidelity", default=None, choices=["low", "high"],
        help="Edits only. Omitted by default; explicit values are passed to the API (support unverified).",
    )
    p.add_argument(
        "--format", dest="output_format", default=None,
        choices=["png", "jpeg", "webp", "gif"],
        help="Output encoding. Default png; animated gif requires Image 2.6 access.",
    )
    p.add_argument("--frames", dest="frame_count", type=int, default=None,
                   help="GIF only: 2-16 frames. API default 9.")
    p.add_argument("--frame-duration", dest="frame_duration_ms", type=int, default=None,
                   help="GIF only: 20-2000 ms per frame, rounded by the API to 10 ms. API default 200.")
    p.add_argument(
        "--compression", dest="output_compression", type=int, default=None,
        help="0-100 compression level for jpeg/webp. Ignored for png.",
    )
    p.add_argument(
        "--user", default=None,
        help="Optional end-user identifier forwarded to OpenAI for abuse tracking.",
    )
    args = p.parse_args()
    image26 = args.model in IMAGE26_MODELS
    model_without_date = re.sub(r"-\d{4}-\d{2}-\d{2}$", "", args.model)
    if not image26 and model_without_date not in IMAGE25_MODELS:
        p.error(f"unsupported model {args.model!r}. Choose {', '.join(supported_models)} or a dated Image 2.5 snapshot.")

    gif = args.output_format == "gif"
    if gif:
        if not image26:
            p.error("--format gif requires a GPT Image 2.6 model")
        if args.mask or args.output_compression is not None:
            p.error("GIF output does not support --mask or --compression")
        if args.frame_count is not None and not 2 <= args.frame_count <= 16:
            p.error("--frames must be between 2 and 16")
        if args.frame_duration_ms is not None and not 20 <= args.frame_duration_ms <= 2000:
            p.error("--frame-duration must be between 20 and 2000 milliseconds")
        if args.file and Path(args.file).suffix.lower() != ".gif":
            p.error("GIF output requires a .gif output filename")
    elif args.frame_count is not None or args.frame_duration_ms is not None:
        p.error("--frames and --frame-duration require --format gif")
    if args.size is None:
        args.size = "auto" if gif else DEFAULT_SIZE
    if args.background == "transparent" and args.output_format in ("jpeg", "gif"):
        p.error("--background transparent requires --format png or webp")
    if not 1 <= args.n <= 10:
        p.error("--n must be between 1 and 10")
    if args.output_compression is not None and not 0 <= args.output_compression <= 100:
        p.error("--compression must be between 0 and 100")
    if args.mask and not args.image:
        p.error("--mask requires --image (edits endpoint only)")
    size = resolve_size(args.size)
    if size != "auto":
        match = re.fullmatch(r"(\d+)x(\d+)", size)
        if not match:
            p.error("--size must be auto, a size shortcut, or WIDTHxHEIGHT")
        width, height = map(int, match.groups())
        if min(width, height) <= 0:
            p.error("--size dimensions must be positive")
        if gif and (width % 16 or height % 16):
            p.error("GIF frame dimensions must be multiples of 16")
        # Enforce the published 2.5 bounds and let the API validate 2.6 limits.
        if not image26 and (max(width, height) > 3840
                or width % 16 or height % 16 or max(width, height) > 3 * min(width, height)
                or not 655360 <= width * height <= 8294400):
            p.error("--size requires 16px multiples, edges <=3840px, aspect ratio <=3:1, and 655360–8294400 pixels")
    return args


def _filter_none(d: dict[str, Any]) -> dict[str, Any]:
    """Drop keys whose value is None — SDK treats missing vs None differently."""
    return {k: v for k, v in d.items() if v is not None}


def _animation_body(args: argparse.Namespace) -> dict[str, Any] | None:
    # Keep compatibility with SDKs whose typed image methods predate GIF fields.
    return _filter_none({"frame_count": args.frame_count,
                         "frame_duration_ms": args.frame_duration_ms}) or None


def call_generate(client: OpenAI, args: argparse.Namespace) -> Any:
    return client.images.generate(**_filter_none({
        "model": args.model,
        "prompt": args.prompt,
        "size": resolve_size(args.size),
        "quality": args.quality,
        "n": args.n,
        "background": args.background,
        "moderation": args.moderation,
        "output_format": args.output_format,
        "output_compression": args.output_compression if args.output_format in ("jpeg", "webp") else None,
        "user": args.user,
        "extra_body": _animation_body(args),
    }))


def call_edit(client: OpenAI, args: argparse.Namespace) -> Any:
    for p in args.image:
        if not p.is_file():
            print(f"error: --image not found: {p}", file=sys.stderr)
            sys.exit(2)
    if args.mask and not args.mask.is_file():
        print(f"error: --mask not found: {args.mask}", file=sys.stderr)
        sys.exit(2)

    image_handles = [p.open("rb") for p in args.image]
    mask_handle = args.mask.open("rb") if args.mask else None
    try:
        return client.images.edit(**_filter_none({
            "model": args.model,
            "image": image_handles,
            "mask": mask_handle,
            "prompt": args.prompt,
            "size": resolve_size(args.size),
            "quality": args.quality,
            "n": args.n,
            "background": args.background,
            "input_fidelity": args.input_fidelity,
            "output_format": args.output_format,
            "output_compression": args.output_compression if args.output_format in ("jpeg", "webp") else None,
            "user": args.user,
            "extra_body": _animation_body(args),
        }))
    finally:
        for h in image_handles:
            h.close()
        if mask_handle:
            mask_handle.close()


def write_outputs(data: list[Any], out_path: Path, n: int) -> list[Path]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for i, item in enumerate(data):
        b64 = getattr(item, "b64_json", None)
        url = getattr(item, "url", None)
        if b64:
            raw = base64.b64decode(b64)
        elif url:
            with urllib.request.urlopen(url, timeout=300) as r:  # noqa: S310 — OpenAI-owned host
                raw = r.read()
        else:
            print(f"error: response item {i} has neither b64_json nor url", file=sys.stderr)
            sys.exit(1)

        if n == 1:
            target = out_path
        else:
            stem = out_path.with_suffix("")
            target = stem.parent / f"{stem.name}_{i}{out_path.suffix}"
        target.write_bytes(raw)
        written.append(target)
    return written


def main() -> int:
    if sys.argv[1:2] == ["animate"]:
        if __package__:
            from .animation import main as animate_main
        else:  # Also support running this PEP 723 script directly.
            from animation import main as animate_main
        return animate_main(sys.argv[2:])
    args = parse_args()

    codex_home = os.environ.get("CODEX_HOME")
    _load_env_chain()
    gateway = None
    if "OPENAI_API_KEY" not in os.environ and "OPENAI_BASE_URL" not in os.environ:
        directory = Path(codex_home).expanduser() if codex_home else Path.home() / ".codex"
        try:
            gateway = read_gateway(directory / "config.toml")
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    if not gateway and not os.environ.get("OPENAI_API_KEY"):
        print(
            "error: Missing gateway credentials. Set OPENAI_API_KEY for your endpoint, or leave both "
            "OPENAI_API_KEY and OPENAI_BASE_URL unset to use a configured Codex gateway.",
            file=sys.stderr,
        )
        return 2

    ext = args.output_format or "png"
    out_path = Path(args.file).expanduser().resolve() if args.file else default_output_path(args.prompt, ext)

    client = OpenAI(max_retries=0, **(gateway or {}))

    try:
        result = call_edit(client, args) if args.image else call_generate(client, args)
    except APIError as e:
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    data = result.data or []
    if not data:
        print(f"error: no image data in response: {result}", file=sys.stderr)
        return 1

    for p in write_outputs(data, out_path, args.n):
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
