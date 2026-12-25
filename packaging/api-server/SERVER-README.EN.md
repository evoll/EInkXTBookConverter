# EInkXT Book Converter — API server

English · [Русская инструкция](SERVER-README.RU.md)

Deploy your own conversion server on a VPS with Docker Engine and Docker Compose.

## Start

1. Extract the archive and open the directory containing `compose.yaml`.
2. Run `cp env.example .env`. Generate a random key with `openssl rand -hex 32` and set `EINKXT_API_KEY` in `.env` to that value. Restrict access with `chmod 600 .env`.
3. Run `docker compose up -d --build`.
4. Check the service locally with `curl -H "X-API-Key: YOUR_KEY" http://127.0.0.1:8000/api/health`. The response contains the status and version.

The container is bound to the VPS loopback interface. To access it from your phone, configure an HTTPS reverse proxy. `Caddyfile.example` provides an example for Caddy installed on the VPS. Replace the domain, point its DNS records to the VPS and apply the Caddy configuration. Allow ports 80 and 443 for Caddy according to your firewall rules. Do not expose port 8000 to the internet.

## Web browser

Open the server’s HTTPS address in your browser. Enter the API key when prompted and select **Connect**. The key stays in page memory and must be entered again after a reload. **Disconnect** clears it. HTTP key entry is allowed only on loopback.

## Android

In app settings, enable **Use server**, enter the HTTPS address and the same API key, then select **Test connection**. To send books that can also be converted locally to the server, enable **Prefer server conversion**. Books are transmitted when the server conversion route is used. Disabling the server returns to local processing.

## Maintenance

Run `docker compose logs -f` to view logs and `docker compose down` to stop the service. To update, extract the new archive into a separate directory, securely copy your `.env` and rebuild the container. Keep the key private. For public access, configure request rate and body-size limits on the reverse proxy, monitor available storage and back up your configuration.

OCR uses the installed Russian and English Tesseract models. KFX is disabled. Large files require sufficient memory, temporary storage and upload capacity. Increasing the upload limit also requires adjusting the reverse proxy and tmpfs. The first build downloads the base image and Python/OS packages.

The server allows two simultaneous book operations by default, including conversion, metadata inspection, previews and EPUB audits. Set `EINKXT_CONCURRENT_CONVERSIONS` in `.env` to a value from 1 to 8, then recreate the container. When all slots are busy, book requests receive HTTP 503 with a Retry-After header. Choose a limit appropriate for the VPS memory and CPU.

The archive includes the pinned PDF.js browser runtime, fonts and WebAssembly assets. Building an archive from source downloads the pinned npm tarball and verifies its SHA-256. For offline packaging, pass `--pdfjs-tarball /path/to/pdfjs-dist-6.5.438.tgz` to `tools/package_api_server.py`.

The archive includes browser OCR, PDF.js and Russian and English recognition models. These files do not require CDN downloads after deployment.
