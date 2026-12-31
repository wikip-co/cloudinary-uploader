# cloudinary-uploader diagrams

Follow [[operation|the operating guide]] alongside these views. The [editable gallery](https://github.com/wikip-co/cloudinary-uploader/tree/main/docs/diagrams) includes the source models and verification notes.

## Architecture

Identify the inputs, local processing and external dependencies.

![cloudinary-uploader Architecture](../docs/diagrams/architecture.png)

## Flow and failure paths

Follow a successful operation and its early exits.

![cloudinary-uploader Flow and failure paths](../docs/diagrams/flow.png)

## Module dependencies

Locate the code responsible for each handoff.

![cloudinary-uploader Module dependencies](../docs/diagrams/modules.png)

## Command entry points

Match the command or control to its implementation.

![cloudinary-uploader Command entry points](../docs/diagrams/cli.png)

## State machine

Check when the operation can finish or require intervention.

![cloudinary-uploader State machine](../docs/diagrams/lifecycle.png)

## Checked statechart

Inspect the modeled transitions alongside the bounded verification report.

![cloudinary-uploader Checked statechart](../docs/diagrams/statechart.png)
