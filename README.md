# cloudinary-uploader

[Published guide](https://wikip-co.github.io/cloudinary-uploader/) · [Component guide](lat.md/lat.md) · [Research handbook](https://wikip-co.github.io/wikip-research-project/) · [Diagrams](docs/diagrams/README.md)

Optional standalone CLI and Python library for uploading, inspecting, listing, downloading, and deleting media assets on Cloudinary, outside the automated research pipeline.

> **Scope:** `cloudinary-uploader` is an **optional standalone media utility** for ad-hoc figure or asset hosting. It is **not** invoked by automated research intake, drafting, or publishing runs.

## At a Glance: Inputs → Steps → Outputs & Safety Stops

- **Inputs:** Local file or directory path(s), optional folder/tags/transforms, and Cloudinary credentials via `CLOUDINARY_URL` or discrete env vars (`--env-file` or `.env`).
- **Steps:** Load credentials → expand/validate local paths → choose single-file or concurrent batch upload (or `exists`/`info`/`list`/`download`/`delete`) → emit structured JSON.
- **Outputs:** JSON envelope on stdout (`{"ok": true, "result": ...}`) with `public_id` and `delivery_url`, or error envelope on stderr (`{"ok": false, "code": "...", "error": "..."}`).
- **Safety stops:**
  - **`--check-exists` requires single-file upload with `--public-id`:** Batch/directory uploads forbid `--public-id` (raising `InvalidArgumentError`), so `--check-exists` only runs on single-file uploads where `--public-id` is set.
  - **No accidental overwrites:** `overwrite` defaults to `False`.
  - **Atomic, traversal-safe downloads:** `download` streams to a temporary file in the destination directory and validates output path containment before atomic `os.replace`.
  - **Credentials stay out of Git:** Supply `CLOUDINARY_URL` or API keys only through local environment variables or an untracked `--env-file`.

## Installation & Configuration

```bash
uv sync
# or install the CLI globally:
uv tool install .
```

Set either `CLOUDINARY_URL` or the three discrete variables (in your shell, `.env`, or `--env-file`):

```bash
export CLOUDINARY_URL="cloudinary://<api_key>:<api_secret>@<cloud_name>"
# or:
export CLOUDINARY_CLOUD_NAME="..."
export CLOUDINARY_API_KEY="..."
export CLOUDINARY_API_SECRET="..."

# Optional default transformation applied to delivery_url:
export CLOUDINARY_DEFAULT_TRANSFORM="w_800,f_auto,q_auto"
```

## CLI Quick Reference

Every subcommand accepts `--env-file PATH` and `--compact`, and returns structured JSON.

| Command | Mode / Notes | Example |
| --- | --- | --- |
| `upload <file>` | Single file; supports `--public-id`, `--check-exists`, `--validate-url`, `--overwrite` | `cloudinary-uploader upload photo.png --folder articles --public-id hero-photo --check-exists --validate-url` |
| `upload <files/dirs...>` | Concurrent batch (`--concurrency 4`); **do not pass `--public-id` or rely on `--check-exists`** | `cloudinary-uploader upload ./assets/images --recursive --ext .png,.webp --folder gallery --concurrency 6` |
| `exists <public_id>` | Read-only existence check (`--resource-type image\|video\|raw`) | `cloudinary-uploader exists articles/hero-photo` |
| `info <public_id>` | Fetch remote metadata and `delivery_url` | `cloudinary-uploader info articles/hero-photo --transform w_400,f_auto` |
| `list` | Filter by `--prefix` **or** `--tag` (mutually exclusive), paginate with `--next-cursor` | `cloudinary-uploader list --prefix articles/ --max-results 50` |
| `download <public_id>` | Atomic download to `--output-dir` or `--output` (`--original` ignores default transform) | `cloudinary-uploader download articles/hero-photo --output ./thumb.png --transform w_400,f_auto` |
| `delete <public_id>` | Delete remote asset (optional `--invalidate` for CDN cache) | `cloudinary-uploader delete articles/hero-photo --invalidate` |

### Single-File vs. Batch Upload Rules

- **Single file (`upload <file>`):**
  - Supports `--public-id <id>` (qualified with `--folder` if provided) and `--check-exists` (queries Cloudinary before upload to populate `exists_before_upload`).
  - Pass `--validate-url` to verify the returned `delivery_url` responds `2xx`/`3xx` to HTTP `HEAD`.
  - Pass `--batch` if you want the batch JSON envelope even for one file.
- **Batch / directory (`upload <path1> <path2>` or directory / `--recursive` / `--ext`):**
  - Runs concurrently (`--concurrency`, default `4`) and collects per-file outcomes without aborting on one error (pass `--fail-fast` to stop on the first failure).
  - `--public-id` is rejected in batch mode; therefore **`--check-exists` does not apply to batch or directory uploads** (pre-check individual IDs with `exists` if needed).

## Python Library Usage

```python
from cloudinary_uploader import CloudinaryClient

client = CloudinaryClient.from_env()

# Single-file upload (supports public_id + check_exists + validate_url)
uploaded = client.upload_file(
    "photo.png",
    folder="articles",
    public_id="hero-photo",
    tags=["blog"],
    transform="w_800,f_auto",
    check_exists=True,
    validate_url=True,
)
print(uploaded.delivery_url)

# Concurrent directory batch upload (no public_id; check_exists is not used)
batch = client.upload_files(
    ["./assets/images"],
    folder="gallery",
    recursive=True,
    extensions=[".png", ".jpg", ".webp"],
    concurrency=4,
)
print(f"{batch.succeeded}/{batch.total} uploaded")
```

## License

MIT
