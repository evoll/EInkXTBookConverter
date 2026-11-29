# Stage 4.22 — Markdown resource export

Native Markdown export now writes embedded, referenced image resources beside the Markdown file in a `<filename>_resources` directory and rewrites image destinations to relative paths. Image bytes from EPUB/FB2/Markdown document resources can therefore be used outside the ebook container.

External, data, absolute, and unresolved image references remain unchanged. Resource names are reduced to safe filename characters, duplicate/existing names receive deterministic hash-based suffixes, and existing user files are not overwritten. Resource export is limited to images referenced by image nodes; this is not a general-purpose extraction of every book resource.
