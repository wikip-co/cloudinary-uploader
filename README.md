# cloudinary-uploader

[Published guide](https://wikip-co.github.io/cloudinary-uploader/) · [Component guide](lat.md/lat.md) · [Research handbook](https://wikip-co.github.io/wikip-research-project/)

[Architecture, commands, modules and behavior diagrams](docs/diagrams/README.md)

Standalone CLI and Python library for uploading, inspecting, listing, downloading, and deleting media assets on Cloudinary, with structured JSON output and concurrent batch upload support.

## Installation

```bash
uv sync
# or run directly via uv tool install / pip install
uv tool install .
```

## Configuration

Set either `CLOUDINARY_URL` or the three discrete environment variables (optionally via `.env` in the working directory or `--env-file`):

```bash
export CLOUDINARY_URL="cloudinary://<api_key>:<api_secret>@<cloud_name>"
# or:
export CLOUDINARY_CLOUD_NAME="..."
export CLOUDINARY_API_KEY="..."
export CLOUDINARY_API_SECRET="..."

# Optional default image/video transformation for delivery_url:
export CLOUDINARY_DEFAULT_TRANSFORM="w_800,f_auto,q_auto"
```

## CLI Usage

Every command outputs a structured JSON envelope (`{"ok": true, "result": ...}` to stdout; `{"ok": false, "code": "...", "error": "..."}` to stderr).

### Upload a single file

```bash
cloudinary-uploader upload photo.png \
  --folder articles \
  --public-id hero-photo \
  --tag blog --tag hero \
  --transform w_800,f_auto \
  --validate-url
```

### Batch / multi-file upload

Pass multiple files and/or directories. Batch mode uploads concurrently (`--concurrency`, default 4) and reports per-file outcomes without aborting on a single failure (pass `--fail-fast` to stop on first error):

```bash
# Multiple explicit files
cloudinary-uploader upload img1.png img2.jpg clip.mp4 --folder gallery --tag batch

# Directory upload (recursive + extension filter)
cloudinary-uploader upload ./assets/images --recursive --ext .png --ext .jpg,.webp --folder assets --concurrency 6
```

### Check existence & fetch metadata

```bash
cloudinary-uploader exists articles/hero-photo
cloudinary-uploader info articles/hero-photo --transform w_400,f_auto
```

### List assets

```bash
cloudinary-uploader list --prefix articles/ --max-results 50
cloudinary-uploader list --tag hero --next-cursor "<cursor>"
```

### Download an asset

Streams to disk atomically (safe against partial writes and filename traversal):

```bash
cloudinary-uploader download articles/hero-photo --output-dir ./downloads
cloudinary-uploader download articles/hero-photo --transform w_400,f_auto --output ./thumb.png
cloudinary-uploader download articles/hero-photo --original --output-dir ./originals
```

### Delete an asset

```bash
cloudinary-uploader delete articles/hero-photo --invalidate
```

## Python Library Usage

```python
from cloudinary_uploader import CloudinaryClient

client = CloudinaryClient.from_env()

uploaded = client.upload_file(
    "photo.png",
    folder="articles",
    public_id="hero-photo",
    tags=["blog"],
    transform="w_800,f_auto",
    validate_url=True,
)
print(uploaded.delivery_url)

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
