# Public-book smoke tests

The opt-in native smoke test downloads four Project Gutenberg EPUB editions:
[Alice's Adventures in Wonderland](https://www.gutenberg.org/ebooks/11),
[Pride and Prejudice](https://www.gutenberg.org/ebooks/1342),
[Three Hundred Aesop's Fables](https://www.gutenberg.org/ebooks/21), and
[War and Peace](https://www.gutenberg.org/ebooks/2600).

Project Gutenberg identifies its collection primarily according to US copyright
law. Check local law and the [Gutenberg license](https://www.gutenberg.org/policy/license.html)
before redistributing editions. The repository contains only source IDs and
SHA-256 hashes, not the books. The downloaded editions retain their notices.

From an installed development environment run

```sh
python tools/corpus_smoke.py --download --cache /path/to/cache --report /path/to/report.json
python tools/corpus_smoke.py --cache /path/to/cache
```

The first command downloads missing editions over HTTPS, limits each download
to 32 MiB and verifies its pinned hash. A changed upstream edition fails the
check and requires review before updating the manifest. The second command
uses only the cache. Neither command modifies source books. Temporary
conversions are removed after the run. The report records failures and elapsed
time without including book text.

Each EPUB is converted to FB2, FB2.zip, FB3, FB3.zip and EPUB with cleanup
enabled and disabled. All FictionBook outputs are converted back to EPUB.
The report compares non-whitespace text, title, authors and the SHA-256 hashes
of distinct source images, including the cover. Native conversion also performs
its structural and text validation. Image placement, link targets, styling and
visual fidelity require separate checks. Android and browser parity are outside
this native corpus test.
The corpus does not yet cover real DOCX, PDF or Russian-language editions.
Use the [public release checklist](PUBLIC_RELEASE.md) for the remaining
acceptance checks.
