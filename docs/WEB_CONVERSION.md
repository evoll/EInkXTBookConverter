# Web conversion deployment

The web application and conversion API are one EInkXT service. The browser does not accept or store an API/server address and never sends books to a user-configured third-party endpoint.

## Run the complete web application on our server

Deploy the repository's Docker service:

```bash
docker compose up --build -d
```

The container serves both:
- the website from `web/`;
- the native conversion and EPUB endpoints from the same FastAPI application.

Put this service behind the server's HTTPS reverse proxy and open the converter at that same origin. The browser calls relative `/api/...` paths; there is no CORS configuration, external API URL, or separate conversion host. Uploaded books are processed in temporary server storage and removed after processing.

## GitHub Pages limitation

GitHub Pages is static hosting. It can build and publish the HTML, CSS, JavaScript and WebAssembly format-policy module, but it cannot run the Python native conversion engine or the EPUB API.

Therefore the GitHub Pages copy is only a static preview and cannot convert or audit books. Do not configure a second server address in the page. The functional converter must be opened from the EInkXT FastAPI application running on our server. The Pages workflow remains a static build/deployment check; it is not the production conversion service.

## Native API

- `GET /api/health` — service health.
- `GET /api/formats` — formats supported by the native dispatcher.
- `POST /api/convert` — desktop-equivalent native conversion.
- `POST /api/epub/audit` — EPUB resource audit.
- `POST /api/epub/repair` — apply only unique, deterministic repairs.
- `POST /api/epub/verify` — verify repaired EPUB and ZIP CRCs.

The browser sends the selected conversion options to the same API origin. The WebAssembly module validates format IDs/routes only; it is not the ebook serializer.
