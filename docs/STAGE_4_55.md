# Stage 4.55 — Markdown superscript/subscript semantic preservation

## Finding

The Markdown exporter treated `sup` and `sub` as internal semantic tags but had no serialization branch for them. The generic inline path consequently emitted only their text, losing typographic meaning in Markdown output.

## Fix

The exporter now serializes these two tags through the existing raw-HTML serializer. That preserves the tag and safe attribute representation while HTML-escaping text and attributes. This is appropriate because CommonMark has no native superscript/subscript syntax. Parser-generated superscript wrappers around Markdown footnote references are handled specially: the exporter emits the native `[^label]` extension syntax, avoiding a regression in footnote serialization.

## Regression coverage

A regression test imports a Markdown fragment containing a class-bearing superscript and a subscript, exports it, re-imports it, and exports it again. Assertions verify that both semantics and the class attribute remain present.

## Boundary

This closes one reproducible Markdown semantic loss only. The broader Stage 4.52 cross-format audit is still in progress; no claim of complete Markdown round-trip fidelity is made.
