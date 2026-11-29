"""Advisory diagnostics for Markdown extensions outside the native feature set."""
from einkxt_book_converter.importers.text import import_markdown


def _diagnostics(tmp_path, source: str) -> list[str]:
    path = tmp_path / "extensions.md"
    path.write_text(source, encoding="utf-8")
    return import_markdown(path).diagnostics


def test_reports_common_non_native_markdown_extensions(tmp_path):
    diagnostics = _diagnostics(tmp_path, """A footnote[^note], math $x+y$, and [[Wiki page]].

[^note]: Footnote text.

$$
x^2 + y^2
$$

> [!WARNING]
> Be careful.

## Heading {#custom-id}

<MyComponent value="x" />
""")
    joined = "\n".join(diagnostics)
    for feature in ("math notation", "wiki links", "MDX/custom components"):
        assert feature in joined
    assert "heading attributes" not in joined  # Stage 4.32 models common ATX attributes.
    assert "GFM alert blocks" not in joined  # Stage 4.28 models alerts natively.
    assert "footnotes" not in joined  # Stage 4.29 models GFM footnotes natively.
    assert all("review before converting" in item for item in diagnostics)


def test_does_not_warn_for_extension_examples_inside_code(tmp_path):
    diagnostics = _diagnostics(tmp_path, r"""```md
[^note]: example
$math$
[[wiki]]
> [!NOTE]
## Heading {#id}
<MyComponent />
```

Inline `[^x] $x$ [[y]]` is literal code.
""")
    assert diagnostics == []


def test_supported_gfm_features_do_not_trigger_extension_warning(tmp_path):
    diagnostics = _diagnostics(tmp_path, """- [x] complete

| A | B |
|---|---:|
| ~~old~~ | https://example.test |
""")
    assert diagnostics == []


def test_diagnostic_counts_occurrences_by_feature(tmp_path):
    diagnostics = _diagnostics(tmp_path, "`$code$` and $one$ plus $two$.\n")
    math = next(item for item in diagnostics if "math notation" in item)
    assert "2 occurrence(s)" in math


def test_does_not_warn_for_code_blocks_nested_in_blockquotes_or_lists(tmp_path):
    diagnostics = _diagnostics(tmp_path, """> ```md
> $math$
> [[wiki]]
> [!WARNING]
> ```

- example
  ```md
  $another$ [[literal]]
  <MyComponent />
  ```
""")
    assert diagnostics == []


def test_does_not_warn_for_multiline_inline_code_spans(tmp_path):
    diagnostics = _diagnostics(tmp_path, """Text ````
$math$ [[wiki]]
<MyComponent />
line ```` continued.
""")
    assert diagnostics == []


def test_diagnostics_still_find_extensions_after_nested_code(tmp_path):
    diagnostics = _diagnostics(tmp_path, """> ```
> $literal$
> ```

Actual math $x+y$ and [[real wiki]].
""")
    joined = "\n".join(diagnostics)
    assert "math notation" in joined
    assert "wiki links" in joined
    assert "2 occurrence(s)" not in joined


def test_masks_code_fences_inside_blockquotes_and_list_containers(tmp_path):
    diagnostics = _diagnostics(tmp_path, """> ```md
> $inside$ [[wiki]]
> <MyComponent />
> ```

- example
  ~~~md
  $also_inside$ [[wiki]]
  <OtherComponent />
  ~~~

Actual math $outside$ and [[real wiki]].
""")
    joined = "\n".join(diagnostics)
    math = next(item for item in diagnostics if "math notation" in item)
    wiki = next(item for item in diagnostics if "wiki links" in item)
    assert "1 occurrence(s)" in math
    assert "1 occurrence(s)" in wiki
    assert "MDX/custom components" not in joined


def test_masks_multiline_inline_code_with_exact_backtick_runs(tmp_path):
    diagnostics = _diagnostics(tmp_path, """A multiline code span: ``literal
$not_math$ [[not_wiki]] <FakeComponent />
`` and real $math$ [[wiki]].
""")
    joined = "\n".join(diagnostics)
    math = next(item for item in diagnostics if "math notation" in item)
    wiki = next(item for item in diagnostics if "wiki links" in item)
    assert "1 occurrence(s)" in math
    assert "1 occurrence(s)" in wiki
    assert "MDX/custom components" not in joined
