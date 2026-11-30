"""Compile the browser WASM policy from WAT and refresh its static base64 payload."""
from __future__ import annotations

import base64
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WAT = ROOT / "web" / "wasm" / "format_core.wat"
SOURCE = ROOT / "web" / "wasm" / "format_core.wasm.b64"
OUTPUT = ROOT / "web" / "wasm" / "format_core.wasm"


def main() -> int:
    compiler = shutil.which("wat2wasm")
    if compiler:
        subprocess.run([compiler, str(WAT), "-o", str(OUTPUT)], check=True)
        module = OUTPUT.read_bytes()
        SOURCE.write_text(base64.b64encode(module).decode("ascii") + "\n", encoding="ascii")
        print(f"Compiled {WAT.relative_to(ROOT)} to {OUTPUT.relative_to(ROOT)}")
    else:
        try:
            module = base64.b64decode(SOURCE.read_text(encoding="ascii").strip(), validate=True)
        except ValueError as exc:
            raise SystemExit(f"Invalid WebAssembly base64 source: {exc}") from exc
        OUTPUT.write_bytes(module)
        print(f"Decoded checked-in WebAssembly payload to {OUTPUT.relative_to(ROOT)}")
    if not module.startswith(b"\0asm\x01\0\0\0"):
        raise SystemExit("Browser core is not a valid WebAssembly v1 module.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
