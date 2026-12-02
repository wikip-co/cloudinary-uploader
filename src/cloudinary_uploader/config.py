from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .errors import ConfigurationError

REQUIRED_ENV_VARS = (
    "CLOUDINARY_CLOUD_NAME",
    "CLOUDINARY_API_KEY",
    "CLOUDINARY_API_SECRET",
)


def _strip_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def parse_dotenv_text(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        normalized_key = key.strip()
        if not normalized_key:
            continue
        values[normalized_key] = _strip_quotes(value.strip())
    return values


def _parse_cloudinary_url(url: str) -> tuple[str | None, str | None, str | None]:
    parsed = urlsplit(url.strip())
    if parsed.scheme != "cloudinary" or not parsed.hostname:
        raise ConfigurationError(
            "Invalid CLOUDINARY_URL; expected cloudinary://<api_key>:<api_secret>@<cloud_name>"
        )
    cloud_name = unquote(parsed.hostname)
    api_key = unquote(parsed.username) if parsed.username is not None else None
    api_secret = unquote(parsed.password) if parsed.password is not None else None
    return cloud_name, api_key, api_secret


@dataclass(frozen=True, slots=True)
class CloudinaryConfig:
    cloud_name: str
    api_key: str
    api_secret: str
    default_transform: str | None = None
    secure: bool = True

    def __post_init__(self) -> None:
        missing = [
            name
            for name, value in (
                ("cloud_name", self.cloud_name),
                ("api_key", self.api_key),
                ("api_secret", self.api_secret),
            )
            if not value or not value.strip()
        ]
        if missing:
            raise ConfigurationError(
                f"Missing required Cloudinary config fields: {', '.join(missing)}"
            )

    @classmethod
    def from_env(
        cls,
        *,
        env_file: str | Path | None = None,
        environ: Mapping[str, str] | None = None,
        load_cwd_dotenv: bool = True,
    ) -> CloudinaryConfig:
        merged: dict[str, str] = {}

        if env_file is not None:
            path = Path(env_file).expanduser()
            if not path.is_file():
                raise ConfigurationError(f"Environment file not found: {path}")
            merged.update(parse_dotenv_text(path.read_text(encoding="utf-8")))
        elif load_cwd_dotenv:
            cwd_env = Path.cwd() / ".env"
            if cwd_env.is_file():
                merged.update(parse_dotenv_text(cwd_env.read_text(encoding="utf-8")))

        source_env = environ if environ is not None else os.environ
        merged.update(source_env)

        cloud_name = merged.get("CLOUDINARY_CLOUD_NAME", "").strip()
        api_key = merged.get("CLOUDINARY_API_KEY", "").strip()
        api_secret = merged.get("CLOUDINARY_API_SECRET", "").strip()

        cloudinary_url = merged.get("CLOUDINARY_URL", "").strip()
        if cloudinary_url and not (cloud_name and api_key and api_secret):
            url_cloud, url_key, url_secret = _parse_cloudinary_url(cloudinary_url)
            cloud_name = cloud_name or (url_cloud or "")
            api_key = api_key or (url_key or "")
            api_secret = api_secret or (url_secret or "")

        missing = [
            env_name
            for env_name, value in (
                ("CLOUDINARY_CLOUD_NAME", cloud_name),
                ("CLOUDINARY_API_KEY", api_key),
                ("CLOUDINARY_API_SECRET", api_secret),
            )
            if not value
        ]
        if missing:
            raise ConfigurationError(
                "Missing Cloudinary credentials: "
                f"{', '.join(missing)} (or set CLOUDINARY_URL)"
            )

        default_transform = merged.get("CLOUDINARY_DEFAULT_TRANSFORM", "").strip() or None

        return cls(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            default_transform=default_transform,
            secure=True,
        )
