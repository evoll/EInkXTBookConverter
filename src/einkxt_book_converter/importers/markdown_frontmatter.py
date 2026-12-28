"""Read bounded YAML front matter from Markdown without interpreting executable tags."""
from __future__ import annotations

from dataclasses import fields

from ..book_model import BookMetadata

_MAX_CHARS = 65536
_MAX_TOKENS = 2048
_KEYS = {"title", "author", "authors", "language", "lang", "identifier",
         "identifiers", "subject", "subjects", "tags", "description", "publisher",
         "date", "series", "series_index", "rights"}


def extract_frontmatter(text: str) -> tuple[str, dict[str, object], list[str]]:
    """Leave ordinary thematic breaks and unsupported metadata in the document."""
    if not text.startswith("---\n"):
        return text, {}, []
    end = text.find("\n---", 4, _MAX_CHARS + 5)
    if end < 0:
        return text, {}, []
    line_end = text.find("\n", end + 1)
    if line_end < 0:
        line_end = len(text)
    if text[end + 1:line_end].strip() != "---":
        return text, {}, []
    source = text[4:end]
    if len(source) > _MAX_CHARS:
        return text, {}, ["Markdown front matter exceeds the size limit."]
    import yaml
    from yaml.tokens import AliasToken, AnchorToken, TagToken, DirectiveToken

    class MetadataLoader(yaml.BaseLoader):
        def construct_mapping(self, node, deep=False):
            keys = set()
            for key, _ in node.value:
                if not isinstance(key, yaml.ScalarNode) or key.value in keys:
                    raise yaml.constructor.ConstructorError(
                        None, None, "duplicate or non-scalar metadata key", key.start_mark
                    )
                keys.add(key.value)
            return super().construct_mapping(node, deep=deep)

    try:
        for index, token in enumerate(yaml.scan(source)):
            if index >= _MAX_TOKENS or isinstance(token, (AliasToken, AnchorToken, TagToken, DirectiveToken)):
                return text, {}, ["Markdown front matter contains unsupported YAML constructs."]
        # BaseLoader keeps dates and numeric identifiers as strings.
        values = yaml.load(source, Loader=MetadataLoader)
    except (yaml.YAMLError, RecursionError, ValueError):
        return text, {}, ["Markdown front matter is invalid and was retained as text."]
    if not isinstance(values, dict) or not any(key in _KEYS for key in values):
        return text, {}, []
    result: dict[str, object] = {}
    for key in ("title", "language", "description", "publisher", "date", "series", "series_index", "rights"):
        value = values.get(key)
        if isinstance(value, str) and value.strip():
            result[key] = value.strip()
    if "language" not in result and isinstance(values.get("lang"), str):
        result["language"] = values["lang"].strip()
    for dest, aliases in (("authors", ("authors", "author")),
                          ("identifiers", ("identifiers", "identifier")),
                          ("subjects", ("subjects", "subject", "tags"))):
        items = []
        for alias in aliases:
            value = values.get(alias)
            if value is None:
                continue
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, dict):
                    item = item.get("name")
                if isinstance(item, str) and item.strip() and item.strip() not in items:
                    items.append(item.strip())
        if items:
            result[dest] = items
    if not result:
        return text, {}, []
    return text[line_end + 1:] if line_end < len(text) else "", result, []


def apply_frontmatter(metadata: BookMetadata, values: dict[str, object]) -> None:
    allowed = {field.name for field in fields(metadata)}
    for key, value in values.items():
        if key in allowed:
            setattr(metadata, key, value)


def render_frontmatter(metadata: BookMetadata) -> str:
    """Write YAML-compatible JSON values that all three clients can read."""
    import json
    values = {}
    for key in ("title", "authors", "language", "identifiers", "subjects", "description",
                "publisher", "date", "series", "series_index", "rights"):
        value = getattr(metadata, key)
        if value:
            values[key] = value
    if not values:
        return ""
    def quoted(value: object) -> str:
        # YAML treats these Unicode separators as line breaks in some parsers.
        return (json.dumps(value, ensure_ascii=False)
                .replace("\u0085", "\\u0085")
                .replace("\u2028", "\\u2028")
                .replace("\u2029", "\\u2029"))

    return "---\n" + "\n".join(f"{key}: {quoted(value)}" for key, value in values.items()) + "\n---\n"
