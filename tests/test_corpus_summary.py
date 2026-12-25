import pytest

from tools.summarize_corpus_reports import expected_routes, summarize


def test_summary_detects_missing_and_duplicate_routes():
    routes = [{"format": fmt, "cleanup": clean, "ok": True}
              for fmt, clean in expected_routes("navigation", "11")]
    report = {"books": [{"id": "11", "routes": routes}]}
    assert summarize("navigation", report, {"11"})["ok"]
    routes.pop()
    result = summarize("navigation", report, {"11", "other"})
    assert not result["ok"] and result["missing"] == ["other"]
    assert result["failures"][0]["reason"] == "incomplete or duplicate routes"


def test_summary_requires_browser_diagnostics_and_rejects_duplicate_ids():
    book = {"id": "standard-epub", "ok": True}
    assert not summarize("browser-navigation", {"books": [book]}, {book["id"]})["ok"]
    with pytest.raises(ValueError, match="duplicate"):
        summarize("browser-navigation", {"books": [book, book]}, {book["id"]})


def test_diagnostic_failures_do_not_hide_required_failures():
    routes = [{"format": fmt, "cleanup": clean, "ok": True}
              for fmt, clean in expected_routes("navigation", "11")]
    book = {"id": "11", "routes": routes, "derived": [{"diagnostic": True, "ok": False}]}
    assert summarize("navigation", {"books": [book]}, {"11"})["ok"]
    routes[0]["ok"] = False
    assert not summarize("navigation", {"books": [book]}, {"11"})["ok"]

def test_summary_exposes_optional_diagnostics_without_failing_acceptance():
    routes = [{"format": fmt, "cleanup": clean, "ok": True}
              for fmt, clean in expected_routes("navigation", "11")]
    book = {"id": "11", "routes": routes, "derived": [
        {"format": "pdf", "diagnostic": True, "ok": False, "error": "conversion failed"},
        {"format": "md", "diagnostic": True, "ok": True},
    ]}
    result = summarize("navigation", {"books": [book]}, {"11"})
    assert result["ok"] and result["diagnostic_checks"] == 2
    assert result["diagnostic_failures"][0]["format"] == "pdf"

def test_public_corpus_workflow_requires_explicit_dispatch_or_marker():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/public-corpus.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "branches: [main]" in workflow
    assert "github.event_name == 'workflow_dispatch' || contains(github.event.head_commit.message, '[public-corpus]')" in workflow
    assert "contents: read" in workflow
