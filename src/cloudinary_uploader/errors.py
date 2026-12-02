from __future__ import annotations


class CloudinaryUploaderError(Exception):
    """Base error for cloudinary-uploader operations."""

    code: str = "cloudinary_uploader_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        if code is not None:
            self.code = code


class ConfigurationError(CloudinaryUploaderError):
    code = "configuration_error"


class InvalidArgumentError(CloudinaryUploaderError):
    code = "invalid_argument"


class LocalFileError(CloudinaryUploaderError):
    code = "local_file_error"


class AssetNotFoundError(CloudinaryUploaderError):
    code = "asset_not_found"


class UploadError(CloudinaryUploaderError):
    code = "upload_error"


class DownloadError(CloudinaryUploaderError):
    code = "download_error"
