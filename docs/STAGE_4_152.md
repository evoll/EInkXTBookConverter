# Stage 4.152 — transitive EPUB resource usage and prune preview

## Changes
- Trace local package resource references from EPUB content nodes and recursively follow CSS @import and url() references.
- Build a stable dependency graph and classify reachable, unreferenced, protected and removable-candidate entries.
- Preserve resources referenced by package properties, cover bytes, navigation/content documents, fonts and unknown binary types.
- Add explicit approval-only pruning with stale/invalid approval rejection; analysis is read-only.
- Remove approved paths from the preserved OPF manifest and refresh cached analysis after pruning.
- Add regression tests for graph traversal and safe pruning.
- Exclude OPF manifest inventories and cached analysis results from semantic reference roots.
- Expose the resource graph and candidate list through the cleanup/CLI analysis report; no deletion occurs during analysis.
- Package version 0.4.112; CI validation pending.
