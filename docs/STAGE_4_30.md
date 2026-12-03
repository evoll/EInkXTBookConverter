# Stage 4.30 — nested Markdown footnote dependencies

This stage extends the native GitHub-style footnote adapter to resolve references
inside footnote definitions, including transitive dependencies and cyclic
references. Each reachable definition is processed once; cycles do not cause
recursive expansion. Reference IDs are allocated globally per note so every
reference has a unique target and every note can generate backlinks.

The importer keeps unused definitions omitted and retains existing diagnostics
for undefined references and duplicate definitions. Code spans and code blocks
remain masked during reference scanning. Added regression tests cover a nested
note dependency, Markdown round-trip, a mutual-reference cycle, and the semantic
noteref/backlink audit.

Definitions nested in blockquotes or list containers are still not claimed as
supported by this stage. Full upstream CommonMark/GFM conformance remains a
separate release gate.
