from pathlib import Path

from einkxt_book_converter import cli


def test_cli_passes_txt_settings_to_conversion(tmp_path: Path, monkeypatch):
    source = tmp_path / "input.txt"
    destination = tmp_path / "output.fb2"
    source.write_text("sample", encoding="utf-8")
    captured = {}

    def fake_convert(src, dst, *, clean, backend, options):
        captured.update(source=src, destination=dst, clean=clean, backend=backend, options=options)

    monkeypatch.setattr(cli, "convert_file", fake_convert)
    monkeypatch.setattr("sys.argv", [
        "einkxt-book-converter", str(source), str(destination),
        "--txt-encoding", "cp1251", "--txt-line-mode", "lines",
    ])

    assert cli.main() == 0
    assert captured["options"].txt_encoding == "cp1251"
    assert captured["options"].txt_line_mode == "lines"


def test_cli_analyze_text_reports_encoding_and_paragraph_count(tmp_path: Path, monkeypatch, capsys):
    source = tmp_path / 'sample.txt'
    source.write_bytes('Первая строка\n\nВторая строка'.encode('cp1251'))
    report = tmp_path / 'report.json'
    monkeypatch.setattr('sys.argv', [
        'einkxt-book-converter', str(source), '--analyze', '--report', str(report)
    ])
    assert cli.main() == 0
    import json
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['text_encoding']['encoding'] == 'cp1251'
    assert payload['text_encoding']['confidence'] == 'low'
    assert payload['text_paragraphs'] == 2
