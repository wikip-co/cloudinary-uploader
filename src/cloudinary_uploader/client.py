from __future__ import annotations

import mimetypes
import os
import re
import tempfile
from collections.abc import Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

import cloudinary
import cloudinary.api
import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinarySDKError
from cloudinary.exceptions import NotFound as CloudinaryNotFound

from .config import CloudinaryConfig
from .errors import (
    AssetNotFoundError,
    CloudinaryUploaderError,
    DownloadError,
    InvalidArgumentError,
    LocalFileError,
    UploadError,
)
from .models import (
    AssetInfo,
    BatchUploadItem,
    BatchUploadResult,
    DeleteResult,
    DownloadResult,
    ListResult,
    UploadResult,
)

ADMIN_RESOURCE_TYPES = frozenset({"image", "video", "raw"})
UPLOAD_RESOURCE_TYPES = frozenset({"auto", "image", "video", "raw"})
DOWNLOAD_CHUNK_BYTES = 65536
_UNSAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def detect_resource_type(path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(path.name)
    if not mime_type:
        return "auto"
    if mime_type.startswith("image/"):
        return "image"
    if mime_type.startswith("video/"):
        return "video"
    return "auto"


def qualify_public_id(public_id: str, folder: str | None = None) -> str:
    cleaned_id = public_id.strip("/")
    if not folder:
        return cleaned_id
    cleaned_folder = folder.strip("/")
    if not cleaned_folder:
        return cleaned_id
    if cleaned_id == cleaned_folder or cleaned_id.startswith(f"{cleaned_folder}/"):
        return cleaned_id
    return f"{cleaned_folder}/{cleaned_id}"


def _validate_admin_resource_type(resource_type: str) -> str:
    if resource_type not in ADMIN_RESOURCE_TYPES:
        allowed = ", ".join(sorted(ADMIN_RESOURCE_TYPES))
        raise InvalidArgumentError(
            f"Invalid resource_type {resource_type!r}; expected one of: {allowed}"
        )
    return resource_type


def _validate_upload_resource_type(resource_type: str) -> str:
    if resource_type not in UPLOAD_RESOURCE_TYPES:
        allowed = ", ".join(sorted(UPLOAD_RESOURCE_TYPES))
        raise InvalidArgumentError(
            f"Invalid resource_type {resource_type!r}; expected one of: {allowed}"
        )
    return resource_type


def _sanitize_filename(public_id: str, suffix: str) -> str:
    leaf = public_id.strip("/").rsplit("/", 1)[-1]
    safe_stem = _UNSAFE_FILENAME_RE.sub("_", leaf).strip("._") or "asset"
    safe_suffix = ""
    if suffix:
        cleaned_suffix = _UNSAFE_FILENAME_RE.sub("", suffix.lstrip("."))
        if cleaned_suffix:
            safe_suffix = f".{cleaned_suffix}"
    if safe_suffix and safe_stem.lower().endswith(safe_suffix.lower()):
        return safe_stem
    return f"{safe_stem}{safe_suffix}"


def _normalize_extensions(extensions: Iterable[str] | None) -> set[str] | None:
    if not extensions:
        return None
    normalized: set[str] = set()
    for raw in extensions:
        for part in raw.split(","):
            ext = part.strip().lower()
            if not ext:
                continue
            normalized.add(ext if ext.startswith(".") else f".{ext}")
    return normalized or None


def expand_input_paths(
    inputs: Sequence[str | Path],
    *,
    recursive: bool = False,
    extensions: Iterable[str] | None = None,
) -> list[Path]:
    """Resolve a mix of file and directory inputs into a deduplicated ordered file list."""
    if not inputs:
        raise InvalidArgumentError("At least one file or directory path is required")

    ext_filter = _normalize_extensions(extensions)
    resolved_files: list[Path] = []
    seen: set[Path] = set()

    for raw in inputs:
        path = Path(raw).expanduser().resolve()
        if not path.exists():
            raise LocalFileError(f"Path not found: {path}")

        if path.is_file():
            if ext_filter is not None and path.suffix.lower() not in ext_filter:
                continue
            if path not in seen:
                seen.add(path)
                resolved_files.append(path)
        elif path.is_dir():
            iterator = path.rglob("*") if recursive else path.iterdir()
            for candidate in sorted(iterator):
                if not candidate.is_file():
                    continue
                if ext_filter is not None and candidate.suffix.lower() not in ext_filter:
                    continue
                resolved = candidate.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    resolved_files.append(resolved)
        else:
            raise LocalFileError(f"Unsupported path type: {path}")

    if not resolved_files:
        raise LocalFileError("No matching files found for upload")

    return resolved_files


def validate_delivery_url(url: str | None, *, timeout: float = 10.0) -> bool:
    if not url:
        return False
    request = Request(url, method="HEAD")
    try:
        with urlopen(request, timeout=timeout) as response:
            return 200 <= response.status < 400
    except (HTTPError, URLError, TimeoutError, OSError):
        return False


# @lat: [[lat.md/operation#Track a media delivery]]
class CloudinaryClient:
    """Typed, standalone client for Cloudinary media asset management."""

    def __init__(self, config: CloudinaryConfig) -> None:
        self.config = config
        cloudinary.config(
            cloud_name=config.cloud_name,
            api_key=config.api_key,
            api_secret=config.api_secret,
            secure=config.secure,
        )

    @classmethod
    def from_env(
        cls,
        *,
        env_file: str | Path | None = None,
        load_cwd_dotenv: bool = True,
    ) -> CloudinaryClient:
        return cls(
            CloudinaryConfig.from_env(
                env_file=env_file,
                load_cwd_dotenv=load_cwd_dotenv,
            )
        )

    def _effective_transform(self, transform: str | None) -> str | None:
        if transform is not None:
            cleaned = transform.strip("/")
            return cleaned or None
        return self.config.default_transform

    def build_delivery_url(
        self,
        public_id: str | None,
        *,
        resource_type: str = "image",
        transform: str | None = None,
    ) -> str | None:
        if not public_id:
            return None
        scheme = "https" if self.config.secure else "http"
        encoded_id = quote(public_id.lstrip("/"), safe="/")
        effective_transform = (
            self._effective_transform(transform)
            if resource_type in {"image", "video"}
            else None
        )
        if effective_transform:
            encoded_transform = quote(effective_transform, safe="/,:")
            return (
                f"{scheme}://res.cloudinary.com/{self.config.cloud_name}"
                f"/{resource_type}/upload/{encoded_transform}/{encoded_id}"
            )
        return (
            f"{scheme}://res.cloudinary.com/{self.config.cloud_name}"
            f"/{resource_type}/upload/{encoded_id}"
        )

    def _asset_from_response(
        self,
        item: dict[str, Any],
        *,
        transform: str | None = None,
    ) -> AssetInfo:
        public_id = str(item.get("public_id") or "")
        resource_type = item.get("resource_type")
        delivery_url = (
            self.build_delivery_url(
                public_id,
                resource_type=resource_type or "image",
                transform=transform,
            )
            if public_id and resource_type in {"image", "video"}
            else item.get("secure_url") or item.get("url")
        )
        raw_tags = item.get("tags")
        tags = [str(t) for t in raw_tags] if isinstance(raw_tags, list) else []
        return AssetInfo(
            asset_id=item.get("asset_id"),
            public_id=public_id,
            resource_type=resource_type,
            format=item.get("format"),
            bytes=item.get("bytes"),
            width=item.get("width"),
            height=item.get("height"),
            created_at=item.get("created_at"),
            secure_url=item.get("secure_url"),
            url=item.get("url"),
            delivery_url=delivery_url,
            tags=tags,
        )

    def exists(self, public_id: str, *, resource_type: str = "image") -> bool:
        if not public_id or not public_id.strip():
            raise InvalidArgumentError("public_id must be non-empty")
        _validate_admin_resource_type(resource_type)
        try:
            cloudinary.api.resource(public_id, resource_type=resource_type)
            return True
        except CloudinaryNotFound:
            return False

    def get_info(
        self,
        public_id: str,
        *,
        resource_type: str = "image",
        transform: str | None = None,
    ) -> AssetInfo:
        if not public_id or not public_id.strip():
            raise InvalidArgumentError("public_id must be non-empty")
        _validate_admin_resource_type(resource_type)
        try:
            resource = cloudinary.api.resource(public_id, resource_type=resource_type)
        except CloudinaryNotFound as exc:
            raise AssetNotFoundError(f"Cloudinary asset not found: {public_id}") from exc
        return self._asset_from_response(resource, transform=transform)

    def list_assets(
        self,
        *,
        prefix: str | None = None,
        tag: str | None = None,
        resource_type: str = "image",
        max_results: int = 20,
        next_cursor: str | None = None,
        transform: str | None = None,
    ) -> ListResult:
        _validate_admin_resource_type(resource_type)
        if prefix and tag:
            raise InvalidArgumentError("Use either prefix or tag, not both")
        if max_results < 1 or max_results > 500:
            raise InvalidArgumentError("max_results must be between 1 and 500")

        query_kwargs: dict[str, Any] = {
            "resource_type": resource_type,
            "max_results": max_results,
        }
        if next_cursor:
            query_kwargs["next_cursor"] = next_cursor

        if tag:
            response = cloudinary.api.resources_by_tag(tag, **query_kwargs)
        else:
            response = cloudinary.api.resources(
                type="upload",
                prefix=prefix,
                **query_kwargs,
            )

        resources = [
            self._asset_from_response(item, transform=transform)
            for item in response.get("resources", [])
        ]
        return ListResult(
            count=len(resources),
            next_cursor=response.get("next_cursor"),
            resources=resources,
        )

    def upload_file(
        self,
        file_path: str | Path,
        *,
        folder: str | None = None,
        public_id: str | None = None,
        resource_type: str = "auto",
        tags: Sequence[str] | None = None,
        overwrite: bool = False,
        transform: str | None = None,
        validate_url: bool = False,
        check_exists: bool = False,
    ) -> UploadResult:
        _validate_upload_resource_type(resource_type)
        path = Path(file_path).expanduser().resolve()
        if not path.is_file():
            raise LocalFileError(f"File not found: {path}")

        effective_resource_type = (
            detect_resource_type(path) if resource_type == "auto" else resource_type
        )

        existing_before_upload: bool | None = None
        if check_exists and public_id:
            lookup_type = (
                effective_resource_type
                if effective_resource_type in ADMIN_RESOURCE_TYPES
                else "image"
            )
            existing_before_upload = self.exists(
                qualify_public_id(public_id, folder),
                resource_type=lookup_type,
            )

        options: dict[str, Any] = {
            "resource_type": effective_resource_type,
            "use_filename": public_id is None,
            "unique_filename": public_id is None,
            "overwrite": overwrite,
        }
        if folder:
            options["folder"] = folder
        if public_id:
            options["public_id"] = public_id
        if tags:
            options["tags"] = list(tags)

        try:
            response = cloudinary.uploader.upload(str(path), **options)
        except CloudinarySDKError as exc:
            raise UploadError(f"Cloudinary upload failed for {path}: {exc}") from exc

        resolved_public_id = str(response.get("public_id") or "")
        resolved_type = response.get("resource_type") or effective_resource_type
        effective_transform = self._effective_transform(transform)

        if effective_transform and resolved_type in {"image", "video"}:
            delivery_url = self.build_delivery_url(
                resolved_public_id,
                resource_type=resolved_type,
                transform=effective_transform,
            )
        else:
            delivery_url = response.get("secure_url") or self.build_delivery_url(
                resolved_public_id,
                resource_type=resolved_type,
            )

        return UploadResult(
            local_path=str(path),
            asset_id=response.get("asset_id"),
            public_id=resolved_public_id,
            version=response.get("version"),
            resource_type=resolved_type,
            format=response.get("format"),
            width=response.get("width"),
            height=response.get("height"),
            bytes=response.get("bytes"),
            created_at=response.get("created_at"),
            original_filename=response.get("original_filename"),
            secure_url=response.get("secure_url"),
            url=response.get("url"),
            delivery_url=delivery_url,
            delivery_url_valid=(
                validate_delivery_url(delivery_url) if validate_url else None
            ),
            exists_before_upload=existing_before_upload,
        )

    def upload_files(
        self,
        inputs: Sequence[str | Path],
        *,
        folder: str | None = None,
        resource_type: str = "auto",
        tags: Sequence[str] | None = None,
        overwrite: bool = False,
        transform: str | None = None,
        validate_url: bool = False,
        check_exists: bool = False,
        recursive: bool = False,
        extensions: Iterable[str] | None = None,
        concurrency: int = 4,
        continue_on_error: bool = True,
    ) -> BatchUploadResult:
        _validate_upload_resource_type(resource_type)
        if concurrency < 1:
            raise InvalidArgumentError("concurrency must be >= 1")

        files = expand_input_paths(
            inputs,
            recursive=recursive,
            extensions=extensions,
        )

        def _upload_one(path: Path) -> BatchUploadItem:
            try:
                result = self.upload_file(
                    path,
                    folder=folder,
                    resource_type=resource_type,
                    tags=tags,
                    overwrite=overwrite,
                    transform=transform,
                    validate_url=validate_url,
                    check_exists=check_exists,
                )
                return BatchUploadItem(local_path=str(path), ok=True, result=result)
            except CloudinaryUploaderError as exc:
                return BatchUploadItem(
                    local_path=str(path),
                    ok=False,
                    error=str(exc),
                    error_code=exc.code,
                )
            except Exception as exc:
                return BatchUploadItem(
                    local_path=str(path),
                    ok=False,
                    error=str(exc),
                    error_code="upload_error",
                )

        items: list[BatchUploadItem | None] = [None] * len(files)

        if concurrency == 1 or len(files) == 1 or not continue_on_error:
            for index, path in enumerate(files):
                item = _upload_one(path)
                items[index] = item
                if not item.ok and not continue_on_error:
                    break
        else:
            max_workers = min(concurrency, len(files))
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_index = {
                    executor.submit(_upload_one, path): idx
                    for idx, path in enumerate(files)
                }
                for future in as_completed(future_to_index):
                    index = future_to_index[future]
                    items[index] = future.result()

        finalized = [item for item in items if item is not None]
        succeeded = sum(1 for item in finalized if item.ok)
        failed = len(finalized) - succeeded
        return BatchUploadResult(
            total=len(finalized),
            succeeded=succeeded,
            failed=failed,
            items=finalized,
        )

    def download_asset(
        self,
        public_id: str,
        *,
        output_dir: str | Path = ".",
        output_file: str | Path | None = None,
        resource_type: str = "image",
        transform: str | None = None,
        original: bool = False,
        timeout: float = 30.0,
    ) -> DownloadResult:
        if not public_id or not public_id.strip():
            raise InvalidArgumentError("public_id must be non-empty")
        _validate_admin_resource_type(resource_type)

        try:
            resource = cloudinary.api.resource(public_id, resource_type=resource_type)
        except CloudinaryNotFound as exc:
            raise AssetNotFoundError(f"Cloudinary asset not found: {public_id}") from exc

        effective_transform = (
            None
            if original or resource_type == "raw"
            else self._effective_transform(transform)
        )

        if effective_transform:
            source_url = self.build_delivery_url(
                public_id,
                resource_type=resource_type,
                transform=effective_transform,
            )
            download_type = "transformed"
        else:
            source_url = resource.get("secure_url") or resource.get("url")
            download_type = "original"

        if not source_url:
            raise DownloadError(
                f"Could not determine a download URL for public ID: {public_id}"
            )

        if output_file is not None:
            destination = Path(output_file).expanduser().resolve()
            destination.parent.mkdir(parents=True, exist_ok=True)
        else:
            out_dir = Path(output_dir).expanduser().resolve()
            out_dir.mkdir(parents=True, exist_ok=True)
            parsed = urlsplit(source_url)
            suffix = Path(parsed.path).suffix
            if not suffix:
                resource_format = resource.get("format")
                suffix = f".{resource_format}" if resource_format else ""
            filename = _sanitize_filename(public_id, suffix)
            destination = (out_dir / filename).resolve()
            if out_dir not in destination.parents:
                raise DownloadError(f"Refusing to write outside output_dir: {destination}")

        temp_path: Path | None = None
        total_bytes = 0
        try:
            request = Request(source_url)
            with (
                urlopen(request, timeout=timeout) as response,
                tempfile.NamedTemporaryFile(
                    dir=destination.parent,
                    prefix=f".{destination.name}.",
                    suffix=".tmp",
                    delete=False,
                ) as tmp,
            ):
                temp_path = Path(tmp.name)
                while True:
                    chunk = response.read(DOWNLOAD_CHUNK_BYTES)
                    if not chunk:
                        break
                    tmp.write(chunk)
                    total_bytes += len(chunk)
            os.replace(temp_path, destination)
            temp_path = None
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise DownloadError(f"Failed to download {public_id}: {exc}") from exc
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink(missing_ok=True)

        return DownloadResult(
            public_id=public_id,
            resource_type=resource_type,
            download_type=download_type,
            source_url=source_url,
            local_path=str(destination),
            bytes=total_bytes,
        )

    def delete_asset(
        self,
        public_id: str,
        *,
        resource_type: str = "image",
        invalidate: bool = False,
    ) -> DeleteResult:
        if not public_id or not public_id.strip():
            raise InvalidArgumentError("public_id must be non-empty")
        _validate_admin_resource_type(resource_type)
        try:
            response = cloudinary.uploader.destroy(
                public_id,
                resource_type=resource_type,
                invalidate=invalidate,
            )
        except CloudinarySDKError as exc:
            raise UploadError(f"Cloudinary delete failed for {public_id}: {exc}") from exc

        outcome = str(response.get("result") or "unknown")
        return DeleteResult(
            public_id=public_id,
            resource_type=resource_type,
            result=outcome,
            deleted=outcome == "ok",
        )
