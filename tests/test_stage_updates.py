from pathlib import Path
import shutil

import pytest

from tools.audit_web_version import audit_web_build
from tools.set_stage_version import update_stage

ROOT = Path(__file__).resolve().parents[1]


def copy_stage_files(root):
    paths = ["pyproject.toml", "README.md", "CHANGELOG.md", "docs/ROADMAP.md",
             "src/einkxt_book_converter/__init__.py", "mobile/flutter/pubspec.yaml",
             "mobile/flutter/android/app/build.gradle", "web/version.json", "web/index.html"]
    paths.extend(str(p.relative_to(ROOT)) for p in (ROOT / "web").glob("*.js"))
    for name in paths:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)


def test_stage_update_preserves_history_and_synchronizes_metadata(tmp_path):
    copy_stage_files(tmp_path)
    old_log = (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8")
    old_readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    update_stage(tmp_path, "5.200", "Candidate checkpoint")
    assert audit_web_build(tmp_path) == []
    assert (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8").endswith(old_log)
    readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "Stage 4.634 PDF outline heading positions" in readme
    assert "0.5.200+5200" in (tmp_path / "mobile/flutter/pubspec.yaml").read_text()
    assert "Stage 4.634 PDF outline heading positions" in old_readme


def test_stage_update_rejects_downgrade_without_writing(tmp_path):
    copy_stage_files(tmp_path)
    old = (tmp_path / "web/version.json").read_bytes()
    with pytest.raises(ValueError):
        update_stage(tmp_path, "4.999", "Invalid")
    assert (tmp_path / "web/version.json").read_bytes() == old
