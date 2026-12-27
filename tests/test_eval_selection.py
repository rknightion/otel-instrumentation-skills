import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/otel-instrumentation-skills"
EVALS = PLUGIN / "evals"
SELECTION_CORPUS = EVALS / "selection-corpus.json"
QUALITY_CORPUS = EVALS / "corpus.json"
SELECTION_DIR = EVALS / "selection"
INVENTORY_PATH = ROOT / "skill-inventory.json"

EXPECTED_QUALITY_IDS = {
    "go-review",
    "dynamic-operation",
    "metric-uid",
    "loki-labels",
    "preserve-context",
    "propagation",
    "duplicate-spans",
    "python-fastapi",
    "node-startup",
    "collector-version",
    "ottl-current",
    "semconv-lookup",
    "go-upgrade",
    "emissions",
    "telemetrygen",
    "no-sampling",
    "explicit-sampling",
    "browser-excluded",
    "cicd-context",
    "collector-silent",
    "ocb-manifest",
    "declarative-config",
    "sdk-versions",
    "span-events-migration",
    "weaver-registry",
}


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    parts = text.split("---", 2)
    assert len(parts) == 3 and parts[0] == "", "missing YAML frontmatter"
    fields: dict[str, str] = {}
    for line in parts[1].strip().splitlines():
        key, value = line.split(": ", 1)
        fields[key.strip()] = value.strip()
    return fields, parts[2].strip()


def yaml_unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return json.loads(value)
    return value


class SelectionSuiteTests(unittest.TestCase):
    def test_existing_quality_corpus_is_preserved(self):
        corpus = json.loads(QUALITY_CORPUS.read_text())
        self.assertEqual({c["id"] for c in corpus}, EXPECTED_QUALITY_IDS)
        self.assertEqual(len(corpus), 25)

    def test_quality_corpus_covers_all_skills(self):
        inventory = json.loads(INVENTORY_PATH.read_text())
        corpus = json.loads(QUALITY_CORPUS.read_text())
        covered = {c["skill"] for c in corpus}
        missing = sorted(set(inventory) - covered)
        self.assertEqual(missing, [], f"quality corpus missing skills: {missing}")

    def test_selection_manifest_covers_all_skills_and_negative_controls(self):
        self.assertTrue(
            SELECTION_CORPUS.is_file(),
            f"Missing selection eval manifest: {SELECTION_CORPUS.relative_to(ROOT)}",
        )
        inventory = json.loads(INVENTORY_PATH.read_text())
        selection = json.loads(SELECTION_CORPUS.read_text())
        self.assertIsInstance(selection, list)
        ids = [c["id"] for c in selection]
        self.assertEqual(len(ids), len(set(ids)), "duplicate selection case IDs")
        self.assertTrue(
            set(ids).isdisjoint(EXPECTED_QUALITY_IDS),
            "selection ID collides with quality corpus",
        )

        covered = {c["skill"] for c in selection if c["skill"] is not None}
        self.assertEqual(covered, set(inventory), "selection suite must cover all 16 skills")

        negatives = [c for c in selection if c["skill"] is None]
        self.assertGreaterEqual(len(negatives), 3, "require at least 3 negative-control cases")

    def test_selection_prompts_do_not_leak_skill_names(self):
        self.assertTrue(
            SELECTION_CORPUS.is_file(),
            f"Missing selection eval manifest: {SELECTION_CORPUS.relative_to(ROOT)}",
        )
        inventory = json.loads(INVENTORY_PATH.read_text())
        selection = json.loads(SELECTION_CORPUS.read_text())
        for case in selection:
            prompt_path = SELECTION_DIR / case["id"] / "prompt.md"
            self.assertTrue(prompt_path.is_file(), f"Missing rendered prompt: {prompt_path}")
            _, body = parse_frontmatter(prompt_path.read_text())
            self.assertEqual(body, case["prompt"].strip())
            for text in (case["prompt"], body):
                lower = text.lower()
                self.assertNotIn("when available", lower, f"{case['id']}: forced-skill phrase")
                for skill in inventory:
                    self.assertNotIn(skill, lower, f"{case['id']}: leaked skill name {skill}")

    def test_selection_graders_and_scaffolds_validate_cleanly(self):
        self.assertTrue(
            SELECTION_CORPUS.is_file(),
            f"Missing selection eval manifest: {SELECTION_CORPUS.relative_to(ROOT)}",
        )
        inventory = json.loads(INVENTORY_PATH.read_text())
        selection = json.loads(SELECTION_CORPUS.read_text())
        self.assertTrue(
            SELECTION_DIR.is_dir(),
            f"Missing selection eval directory: {SELECTION_DIR}",
        )
        rendered_dirs = {p.name for p in SELECTION_DIR.iterdir() if p.is_dir()}
        self.assertEqual(rendered_dirs, {c["id"] for c in selection})

        for case in selection:
            case_dir = SELECTION_DIR / case["id"]
            prompt_fields, _ = parse_frontmatter((case_dir / "prompt.md").read_text())
            self.assertEqual(prompt_fields.get("name"), case["id"])
            self.assertIn("selection", prompt_fields.get("tags", ""))
            self.assertIn("Skill", prompt_fields.get("allowed_tools", ""))

            if case["fixture"] is not None:
                self.assertTrue((EVALS / "fixtures" / case["fixture"]).is_dir())
                self.assertTrue((case_dir / "fixture.sh").is_file())
                case_yaml = (case_dir / "case.yaml").read_text()
                self.assertIn('schema_version: "1.1"', case_yaml)
                self.assertIn(f"name: {case['id']}", case_yaml)
                self.assertIn("scaffold_script: fixture.sh", case_yaml)
            else:
                self.assertFalse((case_dir / "fixture.sh").exists())
                self.assertFalse((case_dir / "case.yaml").exists())

            grader_path = case_dir / "graders/selection.md"
            self.assertTrue(grader_path.is_file(), f"Missing grader: {grader_path}")
            grader_fields, _ = parse_frontmatter(grader_path.read_text())
            self.assertEqual(grader_fields.get("type"), "tool_used")
            self.assertEqual(grader_fields.get("tool"), "Skill")

            skill = case["skill"]
            if skill is None:
                self.assertEqual(grader_fields.get("min"), "0")
                self.assertEqual(grader_fields.get("max"), "0")
                self.assertEqual(grader_fields.get("arm"), "both")
                self.assertNotIn("input_match", grader_fields)
            else:
                self.assertGreaterEqual(int(grader_fields.get("min", "0")), 1)
                pattern = yaml_unquote(grader_fields["input_match"])
                self.assertRegex(json.dumps({"skill": skill}), pattern)
                self.assertRegex(
                    json.dumps({"skill": f"otel-instrumentation-skills:{skill}"}),
                    pattern,
                )
                for other in inventory:
                    if other != skill:
                        self.assertNotRegex(json.dumps({"skill": other}), pattern)
                        self.assertNotRegex(
                            json.dumps({"skill": f"otel-instrumentation-skills:{other}"}),
                            pattern,
                        )

    def test_eval_renderer_and_structural_check_pass(self):
        for cmd in (
            [sys.executable, str(ROOT / "tools/render_evals.py"), "--check"],
            [sys.executable, str(ROOT / "tools/check.py")],
        ):
            res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)


def _load_checker():
    spec = importlib.util.spec_from_file_location("check", ROOT / "tools/check.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CHECK = _load_checker()


class SelectionGateTests(unittest.TestCase):
    def _copy_evals(self, tmp: Path) -> tuple[list[dict], list[str], Path, set[str]]:
        evals_copy = tmp / "evals"
        shutil.copytree(EVALS, evals_copy)
        inventory = json.loads(INVENTORY_PATH.read_text())
        selection = json.loads((evals_copy / "selection-corpus.json").read_text())
        return selection, inventory, evals_copy, EXPECTED_QUALITY_IDS

    def test_gate_rejects_skill_name_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            selection, inventory, evals_copy, quality_ids = self._copy_evals(Path(tmp))
            case = next(c for c in selection if c["skill"] == "otel-go")
            case["prompt"] = "Use otel-go to inspect this service."
            with self.assertRaises(AssertionError) as raised:
                CHECK.validate_selection_corpus(selection, inventory, evals_copy, quality_ids)
            self.assertIn("leaks skill name", str(raised.exception))

    def test_gate_rejects_missing_skill_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            selection, inventory, evals_copy, quality_ids = self._copy_evals(Path(tmp))
            removed = next(c for c in selection if c["skill"] == "otel-weaver")
            selection.remove(removed)
            shutil.rmtree(evals_copy / "selection" / removed["id"])
            with self.assertRaises(AssertionError) as raised:
                CHECK.validate_selection_corpus(selection, inventory, evals_copy, quality_ids)
            self.assertIn("otel-weaver", str(raised.exception))

    def test_gate_rejects_quality_corpus_missing_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, inventory, evals_copy, _ = self._copy_evals(Path(tmp))
            corpus = json.loads((evals_copy / "corpus.json").read_text())
            removed = next(c for c in corpus if c["skill"] == "otel-weaver")
            corpus.remove(removed)
            shutil.rmtree(evals_copy / removed["id"])
            with self.assertRaises(AssertionError) as raised:
                CHECK.validate_quality_corpus(corpus, inventory, evals_copy)
            self.assertIn("otel-weaver", str(raised.exception))

    def test_gate_rejects_missing_negative_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            selection, inventory, evals_copy, quality_ids = self._copy_evals(Path(tmp))
            negatives = [c for c in selection if c["skill"] is None]
            for c in negatives:
                selection.remove(c)
                shutil.rmtree(evals_copy / "selection" / c["id"])
            with self.assertRaises(AssertionError) as raised:
                CHECK.validate_selection_corpus(selection, inventory, evals_copy, quality_ids)
            self.assertIn("negative-control", str(raised.exception))

    def test_gate_rejects_ambiguous_grader_regex(self):
        with tempfile.TemporaryDirectory() as tmp:
            selection, inventory, evals_copy, quality_ids = self._copy_evals(Path(tmp))
            case = next(c for c in selection if c["skill"] == "otel-collector")
            grader = evals_copy / "selection" / case["id"] / "graders/selection.md"
            grader.write_text(
                "---\n"
                "type: tool_used\n"
                "tool: Skill\n"
                'input_match: \'"skill"\\s*:\\s*"(?:[\\w-]+:)?otel-collector\'\n'
                "min: 1\n"
                "---\n"
            )
            with self.assertRaises(AssertionError) as raised:
                CHECK.validate_selection_corpus(selection, inventory, evals_copy, quality_ids)
            self.assertIn("otel-collector-builder", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
