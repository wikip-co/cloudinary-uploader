# cloudinary-uploader diagrams

Optional standalone media utility outside the automated research pipeline. Single-file uploads support `--public-id` with `--check-exists`; batch and directory uploads expand paths concurrently without `--public-id`.

[Source entry point](../../src/cloudinary_uploader/client.py) · [Research atlas](https://wikip-co.github.io/wikip-research-project/architecture/) · Reviewed January 2, 2027

[Architecture](#architecture) · [Flowchart](#flowchart) · [State machine](#state-machine) · [CLI architecture](#cli-architecture) · [Module map](#module-map) · [Checked statechart](#checked-statechart)

## Architecture

[![cloudinary-uploader — Components and information flow](architecture.png)](architecture.svg)

[Open SVG](architecture.svg) · [Editable source](architecture.json)

## Flowchart

[![cloudinary-uploader — Decisions in a single operation](flow.png)](flow.svg)

[Open SVG](flow.svg) · [Editable source](flow.mmd)

## State machine

[![cloudinary-uploader — Events that change the lifecycle state](lifecycle.png)](lifecycle.svg)

[Open SVG](lifecycle.svg) · [Editable source](lifecycle.mmd)

## CLI architecture

[![cloudinary-uploader — Entry points, clients and outputs](cli.png)](cli.svg)

[Open SVG](cli.svg) · [Editable source](cli.json)

## Module map

[![cloudinary-uploader — Selected dependencies and file relationships](modules.png)](modules.svg)

[Open SVG](modules.svg) · [Editable source](modules.json)

## Checked statechart

[![cloudinary-uploader — One bounded decision with explicit failure paths](statechart.png)](statechart.svg)

[Open SVG](statechart.svg) · [Editable source](statechart.mmd)

The UploadPath model only reaches “Report stored asset” when the prerequisite (fileSelected) and the final check both hold. It treats external results as inputs and omits process crashes and concurrent writers. TLC checks this abstraction. Run the code tests separately.

[TLA+ model](UploadPath.tla) · [Config](UploadPath.cfg) · [View](UploadPath.mjs) · [TLC report](verification.txt)

Generated with [diagram-generator](https://github.com/anthonyrussano/diagram-generator/tree/6d75738) using spec, Mermaid and the integrated statechart runtime.
