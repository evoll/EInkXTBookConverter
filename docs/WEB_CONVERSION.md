# Web conversion deployment

The web UI uses the same Python native conversion dispatcher as the desktop application. The checked-in WebAssembly module is a format-policy/route validator; it is not an ebook serializer. Actual import, cleanup, resource processing and export run in the EInkXT FastAPI service.

## Same-origin deployment

The Docker Compose service already serves both the static UI and API on port 8000:

```bash
docker compose up --build -d
```

Put it behind HTTPS using the reverse proxy already used for your service. Open the service URL; no API URL setting is required because the UI and API share an origin.

## GitHub Pages + separately hosted API

1. Deploy the repository's Docker service to a host with HTTPS and a persistent reverse-proxy route to port 8000.
2. Set `EINKXT_CORS_ORIGINS=https://evoll.github.io` in the API container environment. Use the exact origin (scheme + host + optional port), without a path. Multiple origins are comma-separated.
3. Restart the API container.
4. Open GitHub Pages, expand **Conversion settings**, enter the API origin (for example `https://books.example.net`) and click **Connect**.
5. The status should report that the conversion server is connected. The format catalog is loaded from `GET /api/formats`; conversion and EPUB tools use the server's native API.

CORS is restricted to configured origins. Credentials are disabled. The API processes uploaded books in temporary storage and removes the working directory after returning the response. Do not expose the API without HTTPS, upload limits, and a trusted origin configuration.

## Native web capabilities

- Conversion endpoint: `POST /api/convert`.
- EPUB resource audit: `POST /api/epub/audit`.
- Conservative unique-path repair: `POST /api/epub/repair`.
- Post-repair ZIP and resource verification: `POST /api/epub/verify`.
- Format discovery and health: `GET /api/formats`, `GET /api/health`.

The browser sends the same native conversion options used by the desktop engine, including image optimization/profile, grayscale, JPEG quality, chapter splitting, markup cleanup, paragraph detection and text encoding/line handling. Conversion of unsupported native routes returns a clear API error rather than silently switching to Calibre.
