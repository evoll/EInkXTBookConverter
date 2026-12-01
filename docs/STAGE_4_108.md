# Stage 4.108 — Unicode-aware browser chapter analysis

## Word counting
- Browser long-chapter analysis uses Unicode-aware letter and number matching.
- Cyrillic and other scripts are counted consistently with Latin text, including apostrophe- and hyphen-joined tokens.
- The analysis remains advisory: it does not rewrite chapter content or automatically split chapters.

## Validation
- Browser integration coverage checks a Russian-language 125-word chapter and its localized report.
- GitHub Actions validation is pending; successful completion is required before this stage is considered verified.
