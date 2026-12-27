"""Dependency-free structural, packaging and freshness gate; no live OTel claims."""

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "plugins/otel-instrumentation-skills"


def _parse_frontmatter(text: str, label: str) -> tuple[dict[str, str], str]:
    sections = text.split("---", 2)
    assert len(sections) == 3 and sections[0] == "", f"{label}: frontmatter"
    fields = {}
    for line in sections[1].strip().splitlines():
        assert ": " in line, f"{label}: malformed frontmatter line {line!r}"
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip()
    return fields, sections[2].strip()


def _yaml_unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return json.loads(value)
    return value


def _check_no_skill_leak(text: str, inventory: set[str], label: str) -> None:
    lower = text.lower()
    assert "when available" not in lower, f"{label}: prompt forces skill with 'when available'"
    for skill in sorted(inventory):
        assert skill not in lower, f"{label}: prompt leaks skill name {skill!r}"


def validate_quality_corpus(
    corpus: list[dict],
    inventory: list[str],
    evals_dir: Path,
) -> None:
    """Validate quality eval manifest, full skill coverage, prompt frontmatter, and rendered artifacts."""
    inv_set = set(inventory)
    assert isinstance(corpus, list) and corpus, "corpus.json must be a non-empty list"
    ids = [c["id"] for c in corpus]
    assert len(ids) == len(set(ids)), "Duplicate quality case IDs"

    rendered_dirs = {
        p.name
        for p in evals_dir.iterdir()
        if p.is_dir() and p.name not in {"fixtures", "selection"}
    }
    assert rendered_dirs == set(ids), (
        f"Quality directories drift from manifest: {sorted(rendered_dirs ^ set(ids))}"
    )

    covered = {c["skill"] for c in corpus}
    missing = sorted(inv_set - covered)
    assert not missing, f"Quality corpus missing skills: {missing}"
    assert len(corpus) >= len(inv_set), (
        f"Quality corpus must cover all {len(inv_set)} skills, got {len(corpus)} cases"
    )

    for c in corpus:
        assert set(c) == {
            "id",
            "skill",
            "fixture",
            "prompt",
            "pass_criteria",
            "fail_criteria",
        }, f"{c.get('id')}: invalid keys"
        cid = c["id"]
        assert isinstance(cid, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", cid), (
            f"{cid}: invalid id"
        )
        assert c["skill"] in inv_set, f"{cid}: unknown skill {c['skill']!r}"
        assert (evals_dir / "fixtures" / c["fixture"]).is_dir(), (
            f"{cid}: missing fixture {c['fixture']!r}"
        )

        case_dir = evals_dir / cid
        prompt_path = case_dir / "prompt.md"
        assert prompt_path.is_file(), f"{cid}: missing prompt.md"
        prompt_fields, prompt_body = _parse_frontmatter(prompt_path.read_text(), str(prompt_path))
        assert int(prompt_fields.get("max_turns", "0")) > 0, f"{cid}: invalid max_turns"
        assert int(prompt_fields.get("timeout_seconds", "0")) > 0, f"{cid}: invalid timeout_seconds"
        assert "Skill" in prompt_fields.get("allowed_tools", ""), f"{cid}: Skill not allowed"
        assert prompt_body, f"{cid}: empty prompt.md body"
        assert c["prompt"].strip() in prompt_body, (
            f"{cid}: prompt.md body missing corpus prompt text"
        )

        assert (case_dir / "fixture.sh").is_file(), f"{cid}: missing fixture.sh"
        case_yaml_path = case_dir / "case.yaml"
        assert case_yaml_path.is_file(), f"{cid}: missing case.yaml"
        case_yaml_text = case_yaml_path.read_text()
        assert 'schema_version: "1.1"' in case_yaml_text, f"{cid}: case.yaml schema_version"
        assert f"name: {cid}" in case_yaml_text, f"{cid}: case.yaml name"
        assert "scaffold_script: fixture.sh" in case_yaml_text, f"{cid}: case.yaml scaffold"
        assert (case_dir / "graders/criteria.md").is_file(), f"{cid}: missing graders/criteria.md"


def validate_selection_corpus(
    selection: list[dict],
    inventory: list[str],
    evals_dir: Path,
    quality_ids: set[str],
) -> None:
    """Validate selection eval manifest, full skill coverage, negative controls, leak check, and graders."""
    inv_set = set(inventory)
    assert isinstance(selection, list) and selection, (
        "selection-corpus.json must be a non-empty list"
    )
    ids = [c["id"] for c in selection]
    assert len(ids) == len(set(ids)), "Duplicate selection case IDs"
    assert set(ids).isdisjoint(quality_ids), "Selection case ID collides with corpus.json"

    selection_dir = evals_dir / "selection"
    assert selection_dir.is_dir(), f"Missing selection eval directory: {selection_dir}"
    rendered_dirs = {p.name for p in selection_dir.iterdir() if p.is_dir()}
    assert rendered_dirs == set(ids), (
        f"Selection directories drift from manifest: {sorted(rendered_dirs ^ set(ids))}"
    )

    covered = {c["skill"] for c in selection if c["skill"] is not None}
    missing = sorted(inv_set - covered)
    assert not missing, f"Selection suite missing skills: {missing}"

    negatives = [c for c in selection if c["skill"] is None]
    assert len(negatives) >= 3, f"Require at least 3 negative-control cases, got {len(negatives)}"

    for c in selection:
        assert set(c) == {"id", "skill", "fixture", "tags", "prompt"}, (
            f"{c.get('id')}: invalid keys"
        )
        cid = c["id"]
        assert isinstance(cid, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", cid), (
            f"{cid}: invalid id"
        )
        skill = c["skill"]
        assert skill is None or skill in inv_set, f"{cid}: unknown skill {skill!r}"
        fixture = c["fixture"]
        assert fixture is None or (evals_dir / "fixtures" / fixture).is_dir(), (
            f"{cid}: missing fixture {fixture!r}"
        )
        assert isinstance(c["tags"], list) and "selection" in c["tags"], (
            f"{cid}: missing selection tag"
        )
        expected_tag = "negative" if skill is None else "positive"
        assert expected_tag in c["tags"], f"{cid}: missing {expected_tag} tag"
        assert isinstance(c["prompt"], str) and c["prompt"].strip(), f"{cid}: empty prompt"
        _check_no_skill_leak(c["prompt"], inv_set, f"selection-corpus[{cid}]")

        case_dir = selection_dir / cid
        prompt_path = case_dir / "prompt.md"
        assert prompt_path.is_file(), f"{cid}: missing prompt.md"
        prompt_fields, prompt_body = _parse_frontmatter(prompt_path.read_text(), str(prompt_path))
        assert prompt_fields.get("name") == cid, f"{cid}: prompt.md name mismatch"
        assert "selection" in prompt_fields.get("tags", ""), (
            f"{cid}: prompt.md missing selection tag"
        )
        assert int(prompt_fields.get("max_turns", "0")) > 0, f"{cid}: invalid max_turns"
        assert int(prompt_fields.get("timeout_seconds", "0")) > 0, f"{cid}: invalid timeout_seconds"
        assert "Skill" in prompt_fields.get("allowed_tools", ""), f"{cid}: Skill not allowed"
        assert prompt_body == c["prompt"].strip(), f"{cid}: prompt.md body differs from manifest"
        _check_no_skill_leak(prompt_body, inv_set, str(prompt_path))

        if fixture is not None:
            assert (case_dir / "fixture.sh").is_file(), f"{cid}: missing fixture.sh"
            case_yaml_path = case_dir / "case.yaml"
            assert case_yaml_path.is_file(), f"{cid}: missing case.yaml"
            case_yaml_text = case_yaml_path.read_text()
            assert 'schema_version: "1.1"' in case_yaml_text, f"{cid}: case.yaml schema_version"
            assert f"name: {cid}" in case_yaml_text, f"{cid}: case.yaml name"
            assert "scaffold_script: fixture.sh" in case_yaml_text, f"{cid}: case.yaml scaffold"
        else:
            assert not (case_dir / "fixture.sh").exists(), f"{cid}: unexpected fixture.sh"
            assert not (case_dir / "case.yaml").exists(), f"{cid}: unexpected case.yaml"

        grader_path = case_dir / "graders/selection.md"
        assert grader_path.is_file(), f"{cid}: missing graders/selection.md"
        grader_fields, _ = _parse_frontmatter(grader_path.read_text(), str(grader_path))
        assert grader_fields.get("type") == "tool_used", f"{cid}: grader type must be tool_used"
        assert grader_fields.get("tool") == "Skill", f"{cid}: grader tool must be Skill"

        if skill is None:
            assert grader_fields.get("min") == "0", f"{cid}: negative grader min must be 0"
            assert grader_fields.get("max") == "0", f"{cid}: negative grader max must be 0"
            assert grader_fields.get("arm") == "both", f"{cid}: negative grader arm must be both"
            assert "input_match" not in grader_fields, (
                f"{cid}: negative grader must not set input_match"
            )
        else:
            assert int(grader_fields.get("min", "0")) >= 1, (
                f"{cid}: positive grader min must be >= 1"
            )
            pattern = re.compile(_yaml_unquote(grader_fields["input_match"]))
            assert pattern.search(json.dumps({"skill": skill})), (
                f"{cid}: input_match does not match bare skill {skill}"
            )
            assert pattern.search(json.dumps({"skill": f"otel-instrumentation-skills:{skill}"})), (
                f"{cid}: input_match does not match namespaced skill {skill}"
            )
            for other in inv_set - {skill}:
                assert not pattern.search(json.dumps({"skill": other})), (
                    f"{cid}: input_match unexpectedly matches {other}"
                )
                assert not pattern.search(
                    json.dumps({"skill": f"otel-instrumentation-skills:{other}"})
                ), f"{cid}: input_match unexpectedly matches namespaced {other}"


def check():
    for p in ROOT.rglob("*.json"):
        if not any(x.startswith(".") for x in p.relative_to(ROOT).parts[:-1]) or p.name in [
            "plugin.json",
            "marketplace.json",
        ]:
            json.loads(p.read_text())
    extra = sorted(d.name for d in (ROOT / "plugins").iterdir() if d != P)
    assert not extra, f"Unexpected plugin directories: {extra}"
    meta = json.loads((ROOT / "plugin.meta.json").read_text())
    assert re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", meta["version"]), (
        "Invalid release version"
    )
    portable = json.loads((P / "plugin.json").read_text())
    assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert set(portable) <= {
        "$schema",
        "name",
        "version",
        "description",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "extensions",
    }
    inventory = json.loads((ROOT / "skill-inventory.json").read_text())
    files = sorted((P / "skills").glob("*/SKILL.md"))
    assert {p.parent.name for p in files} == set(inventory), "Skill inventory drift"
    assert len(files) == len(inventory) == 16
    for p in files:
        fields, _ = _parse_frontmatter(p.read_text(), str(p))
        assert set(fields) == {"name", "description", "license"}, f"{p}: frontmatter fields"
        name = fields["name"]
        desc = json.loads(fields["description"])
        assert (
            name == p.parent.name
            and len(name) <= 64
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
        )
        assert isinstance(desc, str) and 0 < len(desc) <= 1024
        assert len(p.read_text().splitlines()) < 150, f"{p}: progressive disclosure budget"
        text = p.read_text()
        assert (
            "../../shared/source-policy.md" in text
            and "../../shared/observability-policy.md" in text
        )
    for p in list((P / "skills").rglob("*.md")) + list((P / "shared").glob("*.md")):
        text = p.read_text()
        assert not re.search(r"(?<![\w])v?\d+\.\d+\.\d+(?:b\d+)?", text), (
            f"{p}: replace the embedded release number with a version-specific source lookup"
        )
        assert len(re.findall(r"^\|", text, re.MULTILINE)) < 16, (
            f"{p}: replace frozen fact tables with source lookup and keep durable guidance"
        )
        assert len(text.splitlines()) < 150, f"{p}: oversized instruction"
        assert not re.search(
            r"https?://[^\s)]*dash0|DASH0_TOKEN|ingress\..*dash0", text, re.IGNORECASE
        ), f"{p}: vendor-specific configuration"
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            if "://" in target or target.startswith("#"):
                continue
            resolved = (p.parent / target.split("#")[0]).resolve()
            assert resolved.is_relative_to(P.resolve()), f"{p}: link escapes plugin"
            assert resolved.exists(), f"{p}: missing {target}"
    corpus = json.loads((P / "evals/corpus.json").read_text())
    validate_quality_corpus(corpus, inventory, P / "evals")

    selection_path = P / "evals/selection-corpus.json"
    assert selection_path.is_file(), f"Missing {selection_path}"
    validate_selection_corpus(
        json.loads(selection_path.read_text()),
        inventory,
        P / "evals",
        {c["id"] for c in corpus},
    )

    for p in list((ROOT / "tools").glob("*.py")) + list((P / "scripts").glob("*.py")):
        ast.parse(p.read_text(), filename=str(p))
    if shutil.which("claude"):
        for path in [ROOT, P]:
            subprocess.run(["claude", "plugin", "validate", str(path)], check=True)
    else:
        print("Claude native validation: SKIP (CLI unavailable); structural checks passed")
    print("PASS: structure, JSON, versions, links, freshness lint, scripts and eval fixtures")


if __name__ == "__main__":
    check()
