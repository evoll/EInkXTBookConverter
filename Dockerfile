FROM python:3.15.2-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY web ./web

RUN python -m pip install --no-cache-dir ".[web]"

ENV EINKXT_HOST=0.0.0.0
ENV EINKXT_PORT=8000
ENV EINKXT_WEB_DIR=/app/web
ENV EINKXT_MAX_UPLOAD_MB=128

EXPOSE 8000
CMD ["einkxt-book-converter-server"]
