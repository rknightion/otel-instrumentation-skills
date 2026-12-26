"""Render identical native-eval scaffolds and graders from canonical corpus/fixtures."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "plugins/otel-instrumentation-skills/evals"


def fixture_script(fixture_name: str) -> str:
    files = {
        f.name: f.read_text()
        for f in sorted((EVALS / "fixtures" / fixture_name).iterdir())
        if f.is_file()
    }
    code = (
        "from pathlib import Path\nimport json\nfiles = json.loads("
        + repr(json.dumps(files))
        + ")\nfor name, text in files.items():\n    Path(name).write_text(text)\n"
    )
    return (
        "#!/bin/bash\n"
        "set -euo pipefail\n"
        "uv run --no-project --no-config --script - <<'OTEL_FIXTURE'\n"
        "# /// script\n"
        '# requires-python = ">=3.15"\n'
        "# dependencies = []\n"
        "# ///\n" + code + "OTEL_FIXTURE\n"
    )


def case_yaml(case_id: str) -> str:
    return 'schema_version: "1.1"\nname: ' + case_id + "\ncontext:\n  scaffold_script: fixture.sh\n"


def selection_prompt(case: dict) -> str:
    tags = ", ".join(case["tags"])
    return (
        "---\n"
        f"name: {case['id']}\n"
        f"tags: [{tags}]\n"
        "max_turns: 8\n"
        "timeout_seconds: 120\n"
        "allowed_tools: [Read, Glob, Grep, Skill]\n"
        "---\n\n"
        f"{case['prompt']}\n"
    )


def selection_grader(skill: str | None) -> str:
    if skill is None:
        return "---\ntype: tool_used\ntool: Skill\nmin: 0\nmax: 0\narm: both\n---\n"
    return (
        "---\n"
        "type: tool_used\n"
        "tool: Skill\n"
        f"""input_match: '"skill"\\s*:\\s*"(?:[\\w-]+:)?{skill}"'\n"""
        "min: 1\n"
        "---\n"
    )


def outputs():
    result = {}
    for c in json.loads((EVALS / "corpus.json").read_text()):
        case = EVALS / c["id"]
        result[case / "fixture.sh"] = fixture_script(c["fixture"])
        result[case / "case.yaml"] = case_yaml(c["id"])
        result[case / "graders/criteria.md"] = (
            f"---\ntype: llm\nfocus: trace\nweight: 1\n---\n\nPass only if: {c['pass_criteria']}\n\n{c['fail_criteria']} Judge transcript/tool evidence, not only claims in the final answer. Unavailable tools explicitly reported are limitations, not successful runtime validation.\n"
        )
    selection_path = EVALS / "selection-corpus.json"
    if selection_path.is_file():
        for c in json.loads(selection_path.read_text()):
            case = EVALS / "selection" / c["id"]
            result[case / "prompt.md"] = selection_prompt(c)
            if c["fixture"] is not None:
                result[case / "fixture.sh"] = fixture_script(c["fixture"])
                result[case / "case.yaml"] = case_yaml(c["id"])
            result[case / "graders/selection.md"] = selection_grader(c["skill"])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    stale = []
    for path, content in outputs().items():
        if args.check:
            if not path.exists() or path.read_text() != content:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    if stale:
        p.exit(1, "Stale eval resources; run just render: " + ", ".join(stale) + "\n")
    print("Eval resources current" if args.check else "Eval resources rendered")


if __name__ == "__main__":
    main()
