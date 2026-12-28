# Android and Web beta candidate

The **Prepare Android and VPS beta candidate** workflow can be started manually or by a main commit whose message contains
`[beta-candidate]`. Ordinary pushes skip the candidate job.
It builds three production-signed Android APKs, a self-hosted server archive
with Russian and English instructions, and SHA-256 checksums. It uploads
workflow artifacts only. It creates no tag, GitHub Release or desktop installer.
The workflow fails if the production signing secrets are absent or the certificate
differs from the pinned production identity. Normal development builds may use
the debug identity and are not suitable for distribution.

## Candidate validation

1. Run the workflow on the intended commit. Download the candidate artifact.
2. From the extracted directory run `python verify-checksums.py` on Windows,
   macOS or Linux. Alternatively, run `sha256sum -c SHA256SUMS` where available.
   The Python verifier also rejects unlisted entries. Checksums detect file
   changes relative to the manifest and do not authenticate its origin.
   Read `candidate-manifest.json` for the version, stage, Android build number,
   source commit and workflow run URL. Compare the commit and run with the
   intended GitHub Actions run. This record is covered by SHA256SUMS and is
   informational; it does not independently authenticate the publisher.
3. On a physical Android device, install the signed APK and update it from the
   previous production version. Verify settings persist, then convert single
   FB2.zip and FB3.zip files and nested folders from local and cloud providers.
4. Test cancellation, resumption, duplicate names and low storage. Confirm that
   a failed replacement leaves the original or reports the backup filename.
5. When not explicitly deferred by the owner for beta, deploy the server archive on a clean VPS using `SERVER-README.EN.md` or
   `SERVER-README.RU.md`. Verify HTTPS, rejection without the API key and a
   successful conversion with the key. Test with the production domain.
6. Test the deployed web application in real Chrome, Firefox and Safari,
   including file and folder selection and downloads. Folder saving depends
   on browser capabilities.
7. Record results in the release checklist. Publish only after the required
   checks pass. Desktop installers remain a separate decision.

See [Android device validation](ANDROID_DEVICE_VALIDATION.md) for the scope of
the user-confirmed v0.4.566 checks.

The candidate workflow also starts the exact VPS archive with Docker Compose and checks authentication, static assets and a TXT → FB2 → FB2 ZIP → EPUB conversion over HTTP. The smoke also requires rejection of actual multipart conversion requests with missing or incorrect keys, verifies the served web version and backend health version, and refuses redirects or non-loopback HTTP URLs. The asset audit checks archive contents, CRC integrity, unsafe paths, credential filenames, architecture and version. The workflow
also exercises the shipped Caddy example through a local HTTPS reverse proxy with a temporary local CA. This does not verify a public domain, public certificate or independent VPS. The workflow separately verifies APK signatures with Android build tools. Neither check
replaces an installation or an independent VPS test.

## Comparing conversion engines

Install the native dependencies and optionally `ebook-convert` and `pandoc`
on the test machine. Use local, lawfully obtained source files:

```sh
python tools/compare_engines.py book.html book.docx \
  --formats epub docx --engines native calibre pandoc --report comparison.json
```

The report records source SHA-256, external engine versions, elapsed time,
text and token retention, identical image hashes, metadata equality and
structural count differences. Link diagnostics compare target strings and count
unresolved fragment-only links against IDs in the imported book. Rewritten targets
can be valid and IDs in different source documents can collide. Inspect examples
before treating differences as broken links. Missing engines are marked unavailable and
conversion failures are recorded per route. Engines may not support every
format. Counts include representation differences and are diagnostic rather
than proof of loss. Image re-encoding changes hashes. The tool does not
measure visual fidelity or peak memory.
Inspect representative outputs and use EPUBCheck for EPUB conformance.

## Recording release readiness

Copy `docs/RELEASE_ACCEPTANCE.template.json` outside the candidate directory.
Set its version and commit from `candidate-manifest.json`. Record each check
as `pass`, `fail`, `pending` or `deferred`, with a test result or reason
in the evidence field. The Android install/update P0 and independent VPS/public TLS acceptance may be deferred with
an explicit owner reason for beta. A pending or failed VPS check still blocks readiness; the
packaged Docker/Caddy candidate workflow must pass regardless. The report lists deferred
checks separately; recheck independent VPS before stable release. Other checks must pass.

```sh
python tools/assess_release_readiness.py /path/to/candidate /path/to/acceptance.json \
  --report /path/to/readiness.json
```

The command verifies candidate checksums and structure, compares the evidence
with the candidate commit and version, and prints the assessment. Exit code
0 means all required recorded checks passed, 2 means checks remain open, and
1 means the input or candidate is invalid. The tool does not verify the truth
of manually entered evidence or publish a release. Keep evidence and reports
outside the candidate directory to preserve its checksum manifest.

To include the candidate workflow result, export the matching GitHub Actions
run attempt as JSON using an authenticated GitHub CLI:

```sh
gh api repos/OWNER/REPO/actions/runs/RUN_ID/attempts/ATTEMPT > workflow-run.json
python tools/assess_release_readiness.py /path/to/candidate /path/to/acceptance.json \
  --workflow-run workflow-run.json --report readiness.json
```

The assessment checks the repository, commit, run ID, attempt and workflow
path against the candidate manifest. A completed successful run marks only
the workflow check as passed. An unfinished run remains pending. The local
JSON is evidence supplied by the operator and is not independently authenticated.

### Optional Pages deployment evidence

For a candidate built from a main-branch push, export the Pages workflow run
for that same commit and pass it with `--web-deployment-run pages-run.json`.
The assessment checks the repository, commit, workflow path, branch and event.
A pending or failed supplied run blocks readiness. A successful workflow does
not independently verify the live site or browser acceptance.
