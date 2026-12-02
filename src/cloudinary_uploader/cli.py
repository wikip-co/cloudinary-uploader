from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from .client import CloudinaryClient
from .errors import CloudinaryUploaderError, InvalidArgumentError


def _package_version() -> str:
    try:
        return version("cloudinary-uploader")
    except PackageNotFoundError:
        return "0.1.0"


def _emit_json(payload: dict[str, Any], *, compact: bool, stream: Any) -> None:
    if compact:
        print(json.dumps(payload, separators=(",", ":")), file=stream)
    else:
        print(json.dumps(payload, indent=2), file=stream)


def _build_common_parent() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--env-file",
        default=argparse.SUPPRESS,
        help="Path to a .env file containing Cloudinary credentials.",
    )
    common.add_argument(
        "--compact",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Emit compact single-line JSON output.",
    )
    return common


def build_parser() -> argparse.ArgumentParser:
    common = _build_common_parent()
    parser = argparse.ArgumentParser(
        prog="cloudinary-uploader",
        description="Upload, inspect, list, download, and delete media assets on Cloudinary.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {_package_version()}",
    )
    parser.add_argument(
        "--env-file",
        default=None,
        help="Path to a .env file containing Cloudinary credentials.",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        default=False,
        help="Emit compact single-line JSON output.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # upload
    upload_p = subparsers.add_parser(
        "upload",
        parents=[common],
        help="Upload one or more local files (or directories of files) to Cloudinary.",
    )
    upload_p.add_argument(
        "paths",
        nargs="+",
        help="One or more local file or directory paths to upload.",
    )
    upload_p.add_argument("--folder", help="Optional Cloudinary folder.")
    upload_p.add_argument(
        "--public-id",
        help="Explicit Cloudinary public ID (only valid when uploading a single file).",
    )
    upload_p.add_argument(
        "--resource-type",
        default="auto",
        choices=("auto", "image", "video", "raw"),
        help="Cloudinary resource type (default: auto).",
    )
    upload_p.add_argument(
        "--tag",
        action="append",
        default=[],
        dest="tags",
        help="Tag to attach to uploaded asset(s). Repeat to add multiple tags.",
    )
    upload_p.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing asset with the same public ID.",
    )
    upload_p.add_argument(
        "--transform",
        help="Optional Cloudinary transformation for the returned delivery_url (e.g. w_800,f_auto).",
    )
    upload_p.add_argument(
        "--validate-url",
        action="store_true",
        help="Verify the returned delivery_url responds to an HTTP HEAD request.",
    )
    upload_p.add_argument(
        "--check-exists",
        action="store_true",
        help="Query Cloudinary before upload to populate exists_before_upload (requires --public-id).",
    )
    upload_p.add_argument(
        "--recursive",
        action="store_true",
        help="Recurse into subdirectories when directory paths are provided.",
    )
    upload_p.add_argument(
        "--ext",
        action="append",
        default=[],
        dest="extensions",
        help="Filter batch uploads by file extension (e.g. --ext .png --ext .jpg,webp).",
    )
    upload_p.add_argument(
        "--concurrency",
        type=int,
        default=4,
        help="Maximum parallel uploads in batch mode (default: 4).",
    )
    upload_p.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop a batch upload on the first error instead of continuing.",
    )
    upload_p.add_argument(
        "--batch",
        action="store_true",
        help="Always emit the batch result envelope even for a single file.",
    )

    # exists
    exists_p = subparsers.add_parser(
        "exists",
        parents=[common],
        help="Check whether a Cloudinary public ID exists.",
    )
    exists_p.add_argument("public_id", help="Cloudinary public ID to check.")
    exists_p.add_argument(
        "--resource-type",
        default="image",
        choices=("image", "video", "raw"),
        help="Cloudinary resource type (default: image).",
    )
    exists_p.add_argument(
        "--transform",
        help="Optional transformation to include in the returned delivery_url.",
    )

    # info
    info_p = subparsers.add_parser(
        "info",
        parents=[common],
        help="Fetch metadata for an existing Cloudinary asset.",
    )
    info_p.add_argument("public_id", help="Cloudinary public ID.")
    info_p.add_argument(
        "--resource-type",
        default="image",
        choices=("image", "video", "raw"),
        help="Cloudinary resource type (default: image).",
    )
    info_p.add_argument(
        "--transform",
        help="Optional transformation to include in the returned delivery_url.",
    )

    # list
    list_p = subparsers.add_parser(
        "list",
        parents=[common],
        help="List uploaded Cloudinary assets by prefix or tag.",
    )
    list_p.add_argument("--prefix", help="Filter assets whose public ID starts with this prefix.")
    list_p.add_argument("--tag", help="Filter assets having this tag.")
    list_p.add_argument(
        "--resource-type",
        default="image",
        choices=("image", "video", "raw"),
        help="Cloudinary resource type (default: image).",
    )
    list_p.add_argument(
        "--max-results",
        type=int,
        default=20,
        help="Maximum number of assets to return (1-500, default: 20).",
    )
    list_p.add_argument("--next-cursor", help="Pagination cursor from a previous list call.")
    list_p.add_argument(
        "--transform",
        help="Optional transformation to include in each asset's delivery_url.",
    )

    # download
    download_p = subparsers.add_parser(
        "download",
        parents=[common],
        help="Download an existing Cloudinary asset to local disk.",
    )
    download_p.add_argument("public_id", help="Cloudinary public ID to download.")
    output_group = download_p.add_mutually_exclusive_group()
    output_group.add_argument(
        "--output-dir",
        default=".",
        help="Directory to save the downloaded asset into (default: current directory).",
    )
    output_group.add_argument(
        "--output",
        dest="output_file",
        help="Explicit output file path for the downloaded asset.",
    )
    download_p.add_argument(
        "--resource-type",
        default="image",
        choices=("image", "video", "raw"),
        help="Cloudinary resource type (default: image).",
    )
    download_p.add_argument(
        "--transform",
        help="Download a transformed asset (e.g. w_800,f_auto).",
    )
    download_p.add_argument(
        "--original",
        action="store_true",
        help="Download the original uploaded asset, ignoring any default transform.",
    )

    # delete
    delete_p = subparsers.add_parser(
        "delete",
        parents=[common],
        help="Delete a Cloudinary asset by public ID.",
    )
    delete_p.add_argument("public_id", help="Cloudinary public ID to delete.")
    delete_p.add_argument(
        "--resource-type",
        default="image",
        choices=("image", "video", "raw"),
        help="Cloudinary resource type (default: image).",
    )
    delete_p.add_argument(
        "--invalidate",
        action="store_true",
        help="Invalidate cached CDN copies of the deleted asset.",
    )

    return parser


def _is_batch_upload(args: argparse.Namespace) -> bool:
    if args.batch or len(args.paths) > 1 or args.recursive or args.extensions:
        return True
    first = Path(args.paths[0]).expanduser()
    return first.is_dir()


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    compact: bool = args.compact

    try:
        client = CloudinaryClient.from_env(env_file=args.env_file)

        if args.command == "upload":
            if _is_batch_upload(args):
                if args.public_id:
                    raise InvalidArgumentError(
                        "--public-id cannot be used with multi-file or directory uploads"
                    )
                batch_result = client.upload_files(
                    args.paths,
                    folder=args.folder,
                    resource_type=args.resource_type,
                    tags=args.tags,
                    overwrite=args.overwrite,
                    transform=args.transform,
                    validate_url=args.validate_url,
                    check_exists=args.check_exists,
                    recursive=args.recursive,
                    extensions=args.extensions,
                    concurrency=args.concurrency,
                    continue_on_error=not args.fail_fast,
                )
                all_ok = batch_result.failed == 0
                _emit_json(
                    {"ok": all_ok, "result": batch_result.to_dict()},
                    compact=compact,
                    stream=sys.stdout,
                )
                return 0 if all_ok else 1

            result = client.upload_file(
                args.paths[0],
                folder=args.folder,
                public_id=args.public_id,
                resource_type=args.resource_type,
                tags=args.tags,
                overwrite=args.overwrite,
                transform=args.transform,
                validate_url=args.validate_url,
                check_exists=args.check_exists,
            )
            _emit_json(
                {"ok": True, "result": result.to_dict()},
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        if args.command == "exists":
            found = client.exists(args.public_id, resource_type=args.resource_type)
            delivery_url = (
                client.build_delivery_url(
                    args.public_id,
                    resource_type=args.resource_type,
                    transform=args.transform,
                )
                if args.resource_type in {"image", "video"}
                else None
            )
            _emit_json(
                {
                    "ok": True,
                    "result": {
                        "public_id": args.public_id,
                        "resource_type": args.resource_type,
                        "exists": found,
                        "delivery_url": delivery_url,
                    },
                },
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        if args.command == "info":
            info = client.get_info(
                args.public_id,
                resource_type=args.resource_type,
                transform=args.transform,
            )
            _emit_json(
                {"ok": True, "result": info.to_dict()},
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        if args.command == "list":
            listing = client.list_assets(
                prefix=args.prefix,
                tag=args.tag,
                resource_type=args.resource_type,
                max_results=args.max_results,
                next_cursor=args.next_cursor,
                transform=args.transform,
            )
            _emit_json(
                {"ok": True, "result": listing.to_dict()},
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        if args.command == "download":
            downloaded = client.download_asset(
                args.public_id,
                output_dir=args.output_dir,
                output_file=args.output_file,
                resource_type=args.resource_type,
                transform=args.transform,
                original=args.original,
            )
            _emit_json(
                {"ok": True, "result": downloaded.to_dict()},
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        if args.command == "delete":
            deleted = client.delete_asset(
                args.public_id,
                resource_type=args.resource_type,
                invalidate=args.invalidate,
            )
            _emit_json(
                {"ok": True, "result": deleted.to_dict()},
                compact=compact,
                stream=sys.stdout,
            )
            return 0

        raise InvalidArgumentError(f"Unknown command: {args.command}")
    except CloudinaryUploaderError as exc:
        _emit_json(
            {"ok": False, "code": exc.code, "error": str(exc)},
            compact=compact,
            stream=sys.stderr,
        )
        return 1
    except Exception as exc:
        _emit_json(
            {"ok": False, "code": "unexpected_error", "error": str(exc)},
            compact=compact,
            stream=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
