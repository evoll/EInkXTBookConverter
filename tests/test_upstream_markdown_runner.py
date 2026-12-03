from pathlib import Path
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "tools" / "run_markdown_conformance.py"


def _module():
    spec = importlib.util.spec_from_file_location("markdown_conformance_runner", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upstream_runner_loads_json_and_runs_a_passing_case(tmp_path):
    runner = _module()
    fixture = tmp_path / "mini.json"
    fixture.write_text(json.dumps([{"markdown": "hello\n", "html": "<p>hello</p>\n", "example": 1, "section": "paragraphs"}]), encoding="utf-8")
    cases = runner.load_cases(fixture)
    result = runner.run_suite(
        "mini", cases, runner.build_markdown_parser(gfm=False),
        lambda html: html.rstrip("\n"),
    )
    assert result["total"] == 1
    assert result["failures"] == []
    assert result["truncated"] is False


def test_upstream_runner_reports_renderer_mismatch():
    runner = _module()
    case = {"markdown": "hello\n", "html": "<p>not hello</p>\n", "example": 99}
    result = runner.run_suite(
        "mini", [case], runner.build_markdown_parser(gfm=False),
        lambda html: html.rstrip("\n"),
    )
    assert result["total"] == 1
    assert len(result["failures"]) == 1
    assert "99" in result["failures"][0][0]


def test_upstream_runner_marks_limited_scan_as_truncated():
    runner = _module()
    cases = [
        {"markdown": f"input {i}", "html": f"<p>wrong {i}</p>\n", "example": i}
        for i in range(1, 5)
    ]
    result = runner.run_suite(
        "mini", cases, runner.build_markdown_parser(gfm=False),
        lambda html: html.rstrip("\n"), max_failures=2,
    )
    assert result["total"] == 4
    assert result["scanned"] == 4
    assert result["passed_scanned"] == 0
    assert result["failure_count"] == 4
    assert len(result["failures"]) == 2
    assert result["truncated"] is True


def test_upstream_runner_zero_failure_limit_scans_all_cases():
    runner = _module()
    cases = [
        {"markdown": f"input {i}", "html": f"<p>wrong {i}</p>\n", "example": i}
        for i in range(1, 4)
    ]
    result = runner.run_suite(
        "mini", cases, runner.build_markdown_parser(gfm=False),
        lambda html: html.rstrip("\n"), max_failures=0,
    )
    assert result["scanned"] == 3
    assert result["failure_count"] == 3
    assert len(result["failures"]) == 3
    assert result["truncated"] is False


def test_runner_cli_writes_json_report_with_actual_failure_count(tmp_path):
    import os
    import subprocess
    import sys

    fixture = tmp_path / "cases.json"
    fixture.write_text(json.dumps([
        {"markdown": "alpha\n", "html": "<p>wrong one</p>\n", "example": 1, "section": "one"},
        {"markdown": "beta\n", "html": "<p>wrong two</p>\n", "example": 2, "section": "two"},
        {"markdown": "gamma\n", "html": "<p>gamma</p>\n", "example": 3, "section": "three"},
    ]), encoding="utf-8")
    normalizer = tmp_path / "normalize.py"
    normalizer.write_text("def normalize_html(value):\n    return value.strip()\n", encoding="utf-8")
    report = tmp_path / "report.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    result = subprocess.run([
        sys.executable, str(RUNNER), "--commonmark-json", str(fixture),
        "--normalizer", str(normalizer), "--max-failures", "1",
        "--json-report", str(report),
    ], cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    assert result.returncode == 1
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["total"] == 3
    assert payload["scanned"] == 3
    assert payload["passed_scanned"] == 1
    assert payload["failed"] == 2
    assert payload["failure_details_truncated"] is True
    assert len(payload["suites"][0]["failures"]) == 1


def test_upstream_runner_rejects_malformed_fixture_instead_of_skipping(tmp_path):
    runner = _module()
    fixture = tmp_path / "malformed.json"
    fixture.write_text(json.dumps([
        {"markdown": "valid", "html": "<p>valid</p>"},
        {"markdown": "missing html"},
    ]), encoding="utf-8")
    import pytest
    with pytest.raises(ValueError, match="string field 'html'"):
        runner.load_cases(fixture)


def test_upstream_runner_rejects_empty_fixture(tmp_path):
    runner = _module()
    fixture = tmp_path / "empty.json"
    fixture.write_text("[]", encoding="utf-8")
    import pytest
    with pytest.raises(ValueError, match="zero cases"):
        runner.load_cases(fixture)


def test_conformance_report_records_fixture_and_normalizer_hashes(tmp_path):
    import os
    import subprocess
    import sys

    fixture = tmp_path / "cases.json"
    fixture.write_text(json.dumps([
        {"markdown": "hello\n", "html": "<p>hello</p>\n", "example": 1,
         "section": "paragraphs"},
    ]), encoding="utf-8")
    normalizer = tmp_path / "normalize.py"
    normalizer.write_text("def normalize_html(value):\n    return value.strip()\n", encoding="utf-8")
    report = tmp_path / "report.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    result = subprocess.run([
        sys.executable, str(RUNNER), "--commonmark-json", str(fixture),
        "--normalizer", str(normalizer), "--json-report", str(report),
    ], cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["report_version"] == 2
    assert payload["inputs"]["source_revisions"] == {}
    assert payload["environment"]["python"]
    assert payload["environment"]["markdown_it_py"]
    assert len(payload["inputs"]["normalizer"]["sha256"]) == 64
    assert payload["inputs"]["fixtures"][0]["suite"] == "CommonMark"
    assert len(payload["inputs"]["fixtures"][0]["sha256"]) == 64


def test_conformance_report_records_upstream_source_revisions(tmp_path):
    import os
    import subprocess
    import sys

    fixture = tmp_path / "cases.json"
    fixture.write_text(json.dumps([{"markdown": "hello\n", "html": "<p>hello</p>\n"}]), encoding="utf-8")
    normalizer = tmp_path / "normalize.py"
    normalizer.write_text("def normalize_html(value):\n    return value.strip()\n", encoding="utf-8")
    report = tmp_path / "report.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    result = subprocess.run([
        sys.executable, str(RUNNER), "--commonmark-json", str(fixture),
        "--normalizer", str(normalizer), "--source-revision", "commonmark-spec=abc123",
        "--source-revision", "cmark-gfm=def456", "--json-report", str(report),
    ], cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["inputs"]["source_revisions"] == {
        "commonmark-spec": "abc123", "cmark-gfm": "def456"}


def test_runner_cli_default_retains_all_failure_details(tmp_path):
    import os
    import subprocess
    import sys

    fixture = tmp_path / "cases.json"
    fixture.write_text(json.dumps([
        {"markdown": f"alpha {i}\n", "html": f"<p>incorrect {i}</p>\n",
         "example": i, "section": "default-limit"}
        for i in range(1, 4)
    ]), encoding="utf-8")
    normalizer = tmp_path / "normalize.py"
    normalizer.write_text("def normalize_html(value):\n    return value.strip()\n",
                          encoding="utf-8")
    report = tmp_path / "report.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    result = subprocess.run([
        sys.executable, str(RUNNER), "--commonmark-json", str(fixture),
        "--normalizer", str(normalizer), "--json-report", str(report),
    ], cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    assert result.returncode == 1
    assert "3 failed" in result.stdout
    payload = json.loads(report.read_text(encoding="utf-8"))
    suite = payload["suites"][0]
    assert suite["failed"] == 3
    assert len(suite["failures"]) == 3
    assert suite["failure_details_truncated"] is False
    assert payload["failure_details_truncated"] is False


def test_gfm_core_autolinks_section_uses_commonmark_mode(tmp_path):
    runner = _module()
    fixture = tmp_path / "core-autolinks.json"
    fixture.write_text(json.dumps([
        {"markdown": "http://example.com\n",
         "html": "<p>http://example.com</p>\n",
         "example": 619, "section": "Autolinks"},
    ]), encoding="utf-8")
    result = runner.run_suite(
        "GFM (gfm-core.json)", runner.load_cases(fixture),
        runner.build_markdown_parser(gfm=True), lambda value: value.strip(),
    )
    assert result["failure_count"] == 0



def test_runner_skips_upstream_ignore_sentinel_without_counting_failure():
    runner = _module()
    cases = [
        {"markdown": "supported", "html": "<p>supported</p>\n", "example": 1},
        {"markdown": "ignored", "html": "<ignore>\n", "example": 2},
    ]
    result = runner.run_suite(
        "mini", cases, runner.build_markdown_parser(gfm=False),
        lambda value: value.rstrip("\n"),
    )
    assert result["total"] == 2
    assert result["scanned"] == 1
    assert result["passed_scanned"] == 1
    assert result["failure_count"] == 0
    assert result["skipped"] == 1



def test_runner_skips_pinned_gfm_crash_sentinel_case_20():
    runner = _module()
    case = {"markdown": "sentinel", "html": "<p>not rendered</p>\n",
            "example": 20, "section": "Autolinks"}
    result = runner.run_suite(
        "GFM (gfm-extensions.json)", [case],
        runner.build_markdown_parser(gfm=True), lambda value: value.strip(),
    )
    assert result["scanned"] == 0
    assert result["skipped"] == 1
    assert result["failure_count"] == 0
