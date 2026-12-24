FROM python:3.15.2-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-rus \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY web ./web
RUN pip install --no-cache-dir ".[web,pdf-ocr]" \
    && useradd --create-home --uid 10001 converter
ENV EINKXT_HOST=0.0.0.0 EINKXT_PORT=8000 EINKXT_WEB_DIR=/app/web
USER converter
EXPOSE 8000
CMD ["einkxt-book-converter-server"]
