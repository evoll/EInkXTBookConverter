# Browser and storage acceptance

## Automated coverage

The browser matrix runs Chromium, Firefox and WebKit through Playwright.
It checks EPUB/FictionBook navigation and batch continuation. The folder
acceptance test imports nested directories, checks accessible names and keyboard
operation, and exercises cancellation and recovery from a simulated quota error.
The output picker and filesystem are test doubles in that test. They do not
establish that a particular browser exposes native folder saving.

Run locally after installing the browser-test extra and the desired browsers

```sh
python -m pip install -e ".[test,browser-test]"
python -m playwright install chromium firefox webkit
EINKXT_TEST_BROWSER=chromium python -m pytest -q tests_web/test_navigation_matrix.py tests_web/test_folder_acceptance.py
```

Repeat with `firefox` and `webkit`. Playwright WebKit is useful coverage and
does not replace testing the Safari application.

## Browser behavior

- File and folder selection depends on the browser and operating system.
  Folder import preserves relative subdirectories supplied by the file picker.
- Direct output-folder saving requires `showDirectoryPicker` and permission
  to write. The UI offers the picker only when available. Without it, normal
  downloads are available for individual files. Nested input requires a
  destination folder to preserve its structure.
- If the selected folder reports a quota or permission error, the book remains
  in the queue. Free space or select the folder again and retry.
- Browser download settings control where ordinary downloads are saved.
  Browsers may ask permission for multiple downloads.

## Manual acceptance

On current Chrome, Firefox and Safari, check file selection, folder selection,
keyboard navigation, screen-reader labels, downloads and available folder
saving. Record the browser version and any limitations. For protected VPS
deployments, check the HTTPS address, rejected missing key and successful
conversion with the correct key using the instructions in
[SERVER-README.EN.md](../packaging/api-server/SERVER-README.EN.md) and
[SERVER-README.RU.md](../packaging/api-server/SERVER-README.RU.md).

## Published version verification

The Pages workflow checks the public manifest, HTML version metadata, badge and
application cache key after deployment. It also checks the published build identity
against the exact Git commit when the workflow supplies `--commit`. It retries while the CDN propagates
the new files. A failed verification requires checking the workflow log and
the deployed URL. It does not roll back the deployment automatically.

To check a specific checkout against its public site, run
`python tools/verify_published_web.py https://OWNER.github.io/REPOSITORY/`.
The checkout must match the expected deployed version.
