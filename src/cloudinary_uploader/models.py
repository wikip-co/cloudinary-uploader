from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class AssetInfo:
    asset_id: str | None
    public_id: str
    resource_type: str | None
    format: str | None
    bytes: int | None
    width: int | None
    height: int | None
    created_at: str | None
    secure_url: str | None
    url: str | None
    delivery_url: str | None
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class UploadResult:
    local_path: str
    asset_id: str | None
    public_id: str
    version: int | str | None
    resource_type: str | None
    format: str | None
    width: int | None
    height: int | None
    bytes: int | None
    created_at: str | None
    original_filename: str | None
    secure_url: str | None
    url: str | None
    delivery_url: str | None
    delivery_url_valid: bool | None
    exists_before_upload: bool | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BatchUploadItem:
    local_path: str
    ok: bool
    result: UploadResult | None = None
    error: str | None = None
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "local_path": self.local_path,
            "ok": self.ok,
        }
        if self.result is not None:
            payload["result"] = self.result.to_dict()
        if self.error is not None:
            payload["error"] = self.error
        if self.error_code is not None:
            payload["error_code"] = self.error_code
        return payload


@dataclass(frozen=True, slots=True)
class BatchUploadResult:
    total: int
    succeeded: int
    failed: int
    items: list[BatchUploadItem]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "succeeded": self.succeeded,
            "failed": self.failed,
            "items": [item.to_dict() for item in self.items],
        }


@dataclass(frozen=True, slots=True)
class ListResult:
    count: int
    next_cursor: str | None
    resources: list[AssetInfo]

    def to_dict(self) -> dict[str, Any]:
        return {
            "count": self.count,
            "next_cursor": self.next_cursor,
            "resources": [item.to_dict() for item in self.resources],
        }


@dataclass(frozen=True, slots=True)
class DownloadResult:
    public_id: str
    resource_type: str
    download_type: str
    source_url: str
    local_path: str
    bytes: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class DeleteResult:
    public_id: str
    resource_type: str
    result: str
    deleted: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
