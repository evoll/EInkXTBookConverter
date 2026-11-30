"""Decode the checked-in browser WebAssembly module for validation and packaging."""
from __future__ import annotations

import base64
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "web" / "wasm" / "format_core.wasm.b64"
OUTPUT = ROOT / "web" / "wasm" / "format_core.wasm"


def main() -> int:
    encoded = SOURCE.read_text(encoding="ascii").strip()
    try:
        module = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise SystemExit(f"Invalid WebAssembly base64 source: {exc}") from exc
    if not module.startswith(b"\0asm\x01\0\0\0"):
        raise SystemExit("Browser core is not a valid WebAssembly v1 module.")
    OUTPUT.write_bytes(module)
    print(f"Decoded WebAssembly core ({len(module)} bytes) to {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
