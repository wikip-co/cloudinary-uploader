# cloudinary-uploader diagrams

Visual architecture, CLI surface, single-vs-batch upload flow, and lifecycle for the optional standalone media utility.

Follow [[operation|the operating guide]] alongside these views. The [editable gallery](https://github.com/wikip-co/cloudinary-uploader/tree/main/docs/diagrams) includes the source models and verification notes.

## Architecture

Optional standalone local-to-Cloudinary workflow separating credential config, path expansion, uploads, and read/admin APIs.

![cloudinary-uploader Architecture](../docs/diagrams/architecture.png)

## Flow and failure paths

Single-file (`--public-id` + optional `--check-exists`) vs. batch directory upload path and explicit error exits.

![cloudinary-uploader Flow and failure paths](../docs/diagrams/flow.png)

## Module dependencies

CLI entrypoint, `CloudinaryClient`, config loader, models, and typed errors mapped to each handoff.

![cloudinary-uploader Module dependencies](../docs/diagrams/modules.png)

## Command entry points

`upload` (single-file and batch), `exists`/`info`/`list`, `download`, and `delete` subcommands mapped to outputs.

![cloudinary-uploader Command entry points](../docs/diagrams/cli.png)

## State machine

Asset upload lifecycle from path expansion through API transfer, delivery URL construction, and batch error capture.

![cloudinary-uploader State machine](../docs/diagrams/lifecycle.png)

## Checked statechart

Bounded TLA+ verification of the upload path and explicit failure exits.

![cloudinary-uploader Checked statechart](../docs/diagrams/statechart.png)
