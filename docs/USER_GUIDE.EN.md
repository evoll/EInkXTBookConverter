# EInkXT Book Converter — user guide

[Русский](USER_GUIDE.RU.md)

## Choose your edition

- **Android:** install the signed APK for your device from the [project releases](https://github.com/evoll/EInkXTBookConverter/releases) when the beta is published. Prefer the universal APK if you do not know the architecture. Update using an APK signed by the same publisher; do not uninstall just to resolve an update error, because uninstalling removes app settings.
- **Web:** open [the browser edition](https://evoll.github.io/EInkXTBookConverter/). No installation or conversion server is required. File or folder selection and direct folder saving depend on browser support.
- **Desktop:** see the [installation instructions](../README.md#installation). New desktop installers are not part of the Android/Web beta; existing releases are separate.
- **Your server (optional):** deploy the API archive using [SERVER-README.EN.md](../packaging/api-server/SERVER-README.EN.md). Android server mode is off by default. Only enable it in Settings if you intend to send books to that server; use HTTPS and an API key for public-network use.

## Convert a book

1. Open Converter. Add one or several files, or select a folder. A ZIP-wrapped FictionBook such as `novel.fb2.zip` or `novel.fb3.zip` can be selected as one file; there is no need to unpack it manually.
2. Select the output format. EPUB 3 is a general-purpose starting point; choose a different format if your reader requires it.
3. Choose the reader profile (or Universal). The profile sets the image sizing policy when image optimization is enabled; it does not change your reader's firmware.
4. Use book options and advanced settings when needed. For a first conversion, try the default settings before changing cleanup, image optimization, chapter splitting and metadata options.
5. Convert and save the result. For a folder with subdirectories, choose an output folder to retain the relative paths. For single-file saves, choose a filename that does not overwrite your original.
6. Open the converted book and check its contents, table of contents, illustrations and notes before replacing an older copy.

The supported format list varies by edition and by the optional server. Common ebook and text formats include EPUB 2/3, KEPUB, FB2, FB3, ZIP-wrapped FictionBook, TXT, Markdown, HTML, DOCX, ODT, RTF and DRM-free MOBI/AZW/KF8. In Android the offline PDF output is a PDF-to-PDF searchable-copy route; general book-to-PDF export requires a compatible server. KFX is not available on the public static web edition and has limited native support. The converter does not remove DRM.

## PDF and scans

A PDF with selectable text and a scanned page are different sources. OCR recognizes scanned text, but can misread characters, columns, formulas and tables. Select auto OCR for pages with little text, all-page OCR when needed, or off to keep selectable text only. Browser and Android offline OCR support Russian and English. Android can keep page images in EPUB, or produce a searchable PDF copy when PDF output, searchable text and auto/all OCR are selected. Desktop and self-hosted API OCR depend on the installed language data. See [PDF OCR across platforms](PDF_OCR.md) for the limits and output modes.

## Privacy and troubleshooting

- Local Android and the static Web edition process book contents on the device. When server mode is deliberately used, the selected files are sent to the configured server. Do not send sensitive documents to a server you do not trust.
- If a file becomes unavailable, reselect it from the document provider; if saving fails, grant the destination again or choose a different folder. Free sufficient space for temporary files and converted results.
- If a browser cannot write directly to a folder, use ordinary downloads. See [browser acceptance and limitations](BROWSER_ACCEPTANCE.md).
- Complex document layouts, advanced Word features, embedded fonts, vector art, Kindle-specific resources and navigation may not survive every conversion. EPUB repair applies deterministic or explicitly approved resource matches; keep the original and inspect the resulting copy. See [format preservation policy](FORMAT_POLICY.md).
- To report a problem, use [GitHub Issues](https://github.com/evoll/EInkXTBookConverter/issues). Include the app version, platform, input/output format, selected settings and error text. Attach only a lawfully shareable, non-sensitive example. Do not include an API key, personal book library or private server credentials.

The beta is intended for feedback and does not guarantee identical layout or support for every document. Keep your source books.
