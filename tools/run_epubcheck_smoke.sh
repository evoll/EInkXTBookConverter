#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <directory-containing-generated-epub-samples>" >&2
  exit 2
fi

EPUBCHECK_VERSION="5.4.0"
EPUBCHECK_SHA256="33350c61038e71dfb3d45a76aed04bf5481e6d5500cb780f6e98db8bbd15a28c"
EPUBCHECK_ROOT="${RUNNER_TEMP:-/tmp}/einkxt-epubcheck-${EPUBCHECK_VERSION}"
EPUBCHECK_ZIP="$EPUBCHECK_ROOT/epubcheck-${EPUBCHECK_VERSION}.zip"
SAMPLE_DIR="$1"

mkdir -p "$EPUBCHECK_ROOT"
if [[ ! -f "$EPUBCHECK_ZIP" ]]; then
  curl --fail --location --retry 3 \
    "https://github.com/w3c/epubcheck/releases/download/v${EPUBCHECK_VERSION}/epubcheck-${EPUBCHECK_VERSION}.zip" \
    --output "$EPUBCHECK_ZIP"
fi
printf '%s  %s\n' "$EPUBCHECK_SHA256" "$EPUBCHECK_ZIP" | sha256sum --check --status
unzip -o -q "$EPUBCHECK_ZIP" -d "$EPUBCHECK_ROOT"
EPUBCHECK_JAR="$(find "$EPUBCHECK_ROOT" -type f -name epubcheck.jar -print -quit)"
if [[ -z "$EPUBCHECK_JAR" ]]; then
  echo "EPUBCheck ${EPUBCHECK_VERSION} distribution does not contain epubcheck.jar." >&2
  exit 1
fi

shopt -s nullglob
samples=("$SAMPLE_DIR"/*.epub "$SAMPLE_DIR"/*.epub2)
if [[ ${#samples[@]} -ne 3 ]]; then
  echo "Expected three generated EPUB 2, EPUB 3 and KEPUB samples; found ${#samples[@]}." >&2
  exit 1
fi
for sample in "${samples[@]}"; do
  echo "Validating $(basename "$sample") with EPUBCheck ${EPUBCHECK_VERSION}"
  java -jar "$EPUBCHECK_JAR" "$sample"
done
