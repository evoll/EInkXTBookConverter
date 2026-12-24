"""Verify an Android candidate without exposing signing credentials."""
import argparse
import re
import subprocess
from pathlib import Path

PRODUCTION_CERT = "683a8857b7d6f72a5bd4b1bec5feb104ddffbc463d0631d0f9426526b4511307"


def verify_metadata(badging: str, certificates: str, version: str) -> None:
    package = re.search(r"^package: (.*)$", badging, re.MULTILINE)
    if not package:
        raise ValueError("aapt returned no package metadata")
    fields = dict(re.findall(r"([A-Za-z]+)='([^']*)'", package.group(1)))
    expected = {"name": "com.einkxt.flutter", "versionName": version,
                "versionCode": version.removeprefix("0.").replace(".", "")}
    for key, value in expected.items():
        if fields.get(key) != value:
            raise ValueError(f"APK {key}: expected {value}, got {fields.get(key)!r}")
    digests = re.findall(r"certificate SHA-256 digest:\s*([0-9a-fA-F:]+)", certificates, re.I)
    if len(digests) != 1 or digests[0].replace(":", "").lower() != PRODUCTION_CERT:
        raise ValueError("APK does not have the single pinned production certificate")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--aapt", required=True)
    parser.add_argument("--apksigner", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("apk", type=Path)
    args = parser.parse_args()
    badging = subprocess.check_output([args.aapt, "dump", "badging", str(args.apk)], text=True)
    certs = subprocess.check_output([args.apksigner, "verify", "--print-certs", str(args.apk)], text=True)
    try:
        verify_metadata(badging, certs, args.version)
    except ValueError as exc:
        parser.exit(1, f"{args.apk.name}: {exc}\n")
    print(f"{args.apk.name}: production signature and version verified")


if __name__ == "__main__":
    main()
