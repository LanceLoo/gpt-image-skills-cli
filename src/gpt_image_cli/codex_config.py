"""Read the selected gateway from the Codex user configuration."""
from pathlib import Path
import tomllib
from urllib.parse import urlsplit


def read_gateway(path: Path) -> dict[str, str] | None:
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        raise ValueError(f"Cannot read Codex configuration at {path}. Check its encoding and TOML syntax.") from None

    provider_name = config.get("model_provider")
    if "profile" in config:
        profiles = config.get("profiles")
        name = config["profile"]
        profile = profiles.get(name) if isinstance(profiles, dict) and isinstance(name, str) else None
        if not isinstance(profile, dict):
            raise ValueError("The selected Codex profile was not found in config.toml.")
        provider_name = profile.get("model_provider", provider_name)

    providers = config.get("model_providers")
    if not isinstance(providers, dict) or not isinstance(provider_name, str):
        return None
    provider = providers.get(provider_name)
    if not isinstance(provider, dict):
        return None

    url = provider.get("base_url")
    token = provider.get("experimental_bearer_token")
    if not all(isinstance(value, str) and value.strip() for value in (url, token)):
        raise ValueError("The selected Codex provider needs both base_url and experimental_bearer_token.")
    try:
        parsed = urlsplit(url.strip())
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError
        _ = parsed.port  # Check that an explicit port is valid.
    except ValueError:
        raise ValueError("The selected Codex provider needs a valid HTTP(S) base_url.") from None
    return {"base_url": url.strip(), "api_key": token.strip()}
