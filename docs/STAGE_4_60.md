# Stage 4.60 — cap native MOBI input size

## Change
The native MOBI importer checks the file size before reading its contents and rejects files larger than 512 MiB. This bounds the importer’s initial whole-file allocation in addition to the declared text length and decompression ceilings.

## Regression
A sparse file one byte larger than the limit verifies rejection occurs before file contents are read.
