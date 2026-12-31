# cloudinary-uploader

Resolve approved media inputs and public identifiers before uploading optional assets.

## Operating rule

Separate media delivery from article capture. Review the input list and public identifiers before sending any file. Keep account configuration outside version control.

Start at [[src/cloudinary_uploader/client.py#CloudinaryClient]]. See the [system handbook](https://wikip-co.github.io/wikip-research-project/) for handoffs and [component diagrams](https://github.com/wikip-co/cloudinary-uploader/tree/main/docs/diagrams) for the local flow.

## Verification

Use a test asset and confirm the returned delivery URL. Listing, uploading and deleting are different operations.

Follow [[src/cloudinary_uploader/client.py#validate_delivery_url]] for the corresponding check or workflow.

## Explore

Trace one operation across the commands and the component diagrams.

- [[operation|Track a media delivery]]
- [[diagrams|Architecture and behavior]]
- [All components](https://wikip-co.github.io/wikip-research-project/repositories/)
