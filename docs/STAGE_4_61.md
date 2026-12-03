# Stage 4.61 — bounded FB2 XML and binary import

## Safety limits
- Maximum FB2 source file size: 256 MiB, checked before XML parsing.
- Maximum decoded embedded binary resource: 128 MiB.
- Embedded binary data must be valid base64 after whitespace removal; malformed payloads produce a controlled `FB2ImportError`.

## Regression coverage
- Sparse oversized source file is rejected before parsing.
- Invalid base64 resource is rejected with a resource-specific diagnostic.
