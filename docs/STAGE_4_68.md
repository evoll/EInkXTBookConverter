# Stage 4.68 — resolve KF8 embeds, auxiliary flows, and cover

- Resolves recognized `kindle:embed` URIs to imported image resources.
- Extracts non-primary FDST flows and rewrites `kindle:flow` references, retaining MIME types from URI query parameters.
- Uses EXTH 201 cover offset to select a recognized embedded image as the document cover.
- Regression fixture now includes an embedded PNG reference.
