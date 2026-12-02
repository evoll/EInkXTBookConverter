# Stage 4.149 — safe approved navigation-fragment repair

## Goal
Keep internal-link repair strictly scoped to confirmed missing fragments and prevent generated fragment URLs from becoming invalid when IDs contain Unicode or reserved characters.

## Changes
- Require every repair source to be present in the current read-only navigation audit's missing-fragment set.
- Validate replacement targets against IDs discovered by the same audit.
- Encode replacement fragments as URI fragments while preserving local query data.
- Keep external and cross-document links unchanged.
- Add regression coverage for audit non-mutation, missing noteref targets, approved-only repairs, encoded IDs, and external/cross-document link safety.
- Package version 0.4.109; development checkpoint Stage 4.149.

## Validation
GitHub Actions validation pending.
