# Stage 4.63 — validate complete HUFF/CDIC dictionary boundaries

## Hardening
- Require the declared MOBI header to contain both HUFF/CDIC record-index fields.
- Require every CDIC record to agree on the total phrase count.
- Require phrase offsets to point beyond the CDIC offset table.
- Reject incomplete dictionaries after all declared HUFF/CDIC records are loaded.

## Regression coverage
- Phrase offset points into the CDIC offset table.
- CDIC dictionary claims more phrases than the records contain.
