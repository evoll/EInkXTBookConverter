from pathlib import Path
import re
import textwrap


def test_release_workflow_embedded_python_scripts_compile():
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "release.yml"
    source = workflow.read_text(encoding="utf-8")
    scripts = re.findall(
        r"(?m)^[ \t]*python - <<'PY'\n(.*?)^[ \t]*PY[ \t]*$",
        source,
        flags=re.DOTALL,
    )
    assert len(scripts) == 2
    for index, script in enumerate(scripts):
        compile(textwrap.dedent(script), f"release-workflow-script-{index}", "exec")
