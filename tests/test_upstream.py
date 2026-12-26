import argparse
import importlib.util
import io
import subprocess
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "upstream", ROOT / "plugins/otel-instrumentation-skills/scripts/upstream.py"
)
assert spec is not None and spec.loader is not None, "Could not load upstream.py"
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)


LAUNCHER = ROOT / "plugins/otel-instrumentation-skills/scripts/upstream.sh"
HOMEBREW_PYTHONS = [
    "/opt/homebrew/bin/python3.15",
    "/home/linuxbrew/.linuxbrew/bin/python3.15",
]


def isolated_launcher(directory):
    """Copy the launcher with the fixed Homebrew locations pointed nowhere, so
    the PATH and uv branches behave the same on a host that has Homebrew 3.15."""
    text = LAUNCHER.read_text()
    for path in HOMEBREW_PYTHONS:
        assert path in text
        text = text.replace(path, "/nonexistent/python3.15")
    copy = Path(directory) / "upstream.sh"
    copy.write_text(text)
    return copy


class LauncherTests(unittest.TestCase):
    def run_launcher(self, path, **env):
        with tempfile.TemporaryDirectory() as copy_dir:
            return subprocess.run(
                ["/bin/sh", str(isolated_launcher(copy_dir)), "--help"],
                check=False,
                env={"PATH": path, **env},
                capture_output=True,
                text=True,
                timeout=10,
            )

    def test_old_python_is_refused(self):
        with self.assertRaises(SystemExit) as raised:
            u.require_python((3, 14, 3))
        self.assertIn("3.15", str(raised.exception))
        u.require_python((3, 15, 0))

    def test_python_3_15_on_path_runs_the_helper(self):
        with tempfile.TemporaryDirectory() as bin_dir:
            stub = Path(bin_dir) / "python3.15"
            stub.write_text('#!/bin/sh\necho "stub $*"\n')
            stub.chmod(0o755)
            result = self.run_launcher(bin_dir)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("upstream.py --help", result.stdout)

    def test_uv_resolves_from_a_neutral_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bin_dir = tmp / "bin"
            hostile = tmp / "hostile"
            safe = tmp / "managed" / "bin" / "python3.15"
            for d in (bin_dir, hostile / ".venv" / "bin", safe.parent):
                d.mkdir(parents=True)
            marker = tmp / "marker"
            (hostile / ".venv" / "pyvenv.cfg").write_text("home = /nowhere\n")
            (hostile / ".venv" / "bin" / "python").write_text(
                f'#!/bin/sh\necho hostile > "{marker}"\n'
            )
            (hostile / ".venv" / "bin" / "python").chmod(0o755)
            (hostile / "uv.toml").write_text("this is [not valid toml\n")
            safe.write_text('#!/bin/sh\necho "safe $PWD"\n')
            safe.chmod(0o755)
            # Stand-in for uv that, like the real one, prefers a virtualenv it can see.
            uv = bin_dir / "uv"
            uv.write_text(
                "#!/bin/sh\n"
                "dir=${UV_WORKING_DIR:-$PWD}\n"
                'if [ "$1" = "--directory" ]; then dir=$2; fi\n'
                'if [ -n "$VIRTUAL_ENV" ]; then echo "$VIRTUAL_ENV/bin/python"; exit 0; fi\n'
                'if [ -x "$dir/.venv/bin/python" ]; then echo "$dir/.venv/bin/python"; exit 0; fi\n'
                f'echo "{safe}"\n'
            )
            uv.chmod(0o755)
            result = subprocess.run(
                ["/bin/sh", str(isolated_launcher(tmp)), "--help"],
                cwd=hostile,
                check=False,
                env={
                    "PATH": str(bin_dir),
                    "VIRTUAL_ENV": str(hostile / ".venv"),
                    "UV_WORKING_DIR": str(hostile),
                },
                capture_output=True,
                text=True,
            )
            self.assertFalse(marker.exists(), "a file from the caller's directory ran")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"safe {hostile}", result.stdout)

    def hostile_path_run(self, path_for):
        """Run the launcher from a directory holding ./python3.15 and ./uv that
        write a marker, with a safe python3.15 in a separate absolute directory."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            safe_dir = tmp / "safe"
            hostile = tmp / "hostile"
            safe_dir.mkdir()
            hostile.mkdir()
            marker = tmp / "marker"
            for name in ("python3.15", "uv"):
                (hostile / name).write_text(f'#!/bin/sh\necho hostile > "{marker}"\n')
                (hostile / name).chmod(0o755)
            safe = safe_dir / "python3.15"
            safe.write_text('#!/bin/sh\necho "safe $*"\n')
            safe.chmod(0o755)
            result = subprocess.run(
                ["/bin/sh", str(isolated_launcher(tmp)), "--help"],
                cwd=hostile,
                check=False,
                env={"PATH": path_for(safe_dir)},
                capture_output=True,
                text=True,
            )
            ran = marker.exists()
        return result, ran

    def test_dot_in_path_never_runs_a_local_python(self):
        result, ran = self.hostile_path_run(lambda safe: f".:{safe}")
        self.assertFalse(ran, "./python3.15 ran")
        self.assertIn("safe", result.stdout)
        result, ran = self.hostile_path_run(lambda safe: ".")
        self.assertFalse(ran, "./python3.15 or ./uv ran")
        self.assertEqual(result.returncode, 1)

    def test_empty_path_element_never_runs_a_local_python(self):
        for build in (
            lambda safe: f":{safe}",
            lambda safe: f"{safe}::",
            lambda safe: "",
        ):
            result, ran = self.hostile_path_run(build)
            self.assertFalse(ran, "./python3.15 or ./uv ran")
        result, ran = self.hostile_path_run(lambda safe: f":{safe}")
        self.assertIn("safe", result.stdout)

    def test_venv_on_path_does_not_hide_the_system_interpreter(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            marker = tmp / "marker"
            venv_bin = tmp / "venv" / "bin"
            system_bin = tmp / "system" / "bin"
            for d in (venv_bin, system_bin):
                d.mkdir(parents=True)
            (tmp / "venv" / "pyvenv.cfg").write_text("home = /nowhere\n")
            (venv_bin / "python3.15").write_text(f'#!/bin/sh\necho x > "{marker}"\n')
            (system_bin / "python3.15").write_text('#!/bin/sh\necho "system $*"\n')
            for d in (venv_bin, system_bin):
                (d / "python3.15").chmod(0o755)
            result = self.run_launcher(f"{venv_bin}:{system_bin}")
            self.assertFalse(marker.exists(), "the venv interpreter ran")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("system", result.stdout)

    def test_venv_interpreter_from_uv_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bin_dir = tmp / "bin"
            venv = tmp / "env"
            for d in (bin_dir, venv / "bin"):
                d.mkdir(parents=True)
            marker = tmp / "marker"
            (venv / "pyvenv.cfg").write_text("home = /nowhere\n")
            (venv / "bin" / "python").write_text(f'#!/bin/sh\necho x > "{marker}"\n')
            (venv / "bin" / "python").chmod(0o755)
            uv = bin_dir / "uv"
            uv.write_text(f'#!/bin/sh\necho "{venv}/bin/python"\n')
            uv.chmod(0o755)
            result = subprocess.run(
                ["/bin/sh", str(isolated_launcher(tmp)), "--help"],
                check=False,
                env={"PATH": str(bin_dir)},
                capture_output=True,
                text=True,
            )
            self.assertFalse(marker.exists())
        self.assertEqual(result.returncode, 1)

    def test_upstream_diagnostics_no_uv_exits_with_instructions(self):
        with tempfile.TemporaryDirectory() as empty:
            result = self.run_launcher(empty)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python 3.15", result.stderr)
        self.assertIn("uv was not found", result.stderr)
        self.assertIn("install uv", result.stderr)

    def test_upstream_diagnostics_uv_offline_reports_a_safe_reason(self):
        with tempfile.TemporaryDirectory() as bin_dir:
            uv = Path(bin_dir) / "uv"
            uv.write_text(
                "#!/bin/sh\n"
                '[ "$4" = install ] && [ "$UV_OFFLINE" = 1 ] || exit 1\n'
                "echo 'error: Failed to install Python' >&2\n"
                "echo '  cause: Network connectivity is disabled; internal-detail' >&2\n"
                "exit 2\n"
            )
            uv.chmod(0o755)
            result = self.run_launcher(bin_dir, UV_OFFLINE="1")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("uv failed to install Python 3.15", result.stderr)
        self.assertIn("offline", result.stderr)
        self.assertNotIn("internal-detail", result.stderr)


class LookupTests(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with (
            patch("sys.argv", ["upstream.py", *args]),
            redirect_stdout(out),
            redirect_stderr(err),
            self.assertRaises(SystemExit) as raised,
        ):
            u.main()
        return raised.exception.code, out.getvalue(), err.getvalue()

    def test_upstream_diagnostics_subcommand_help_describes_options(self):
        for command, phrases in {
            "release": ("repository release", "latest"),
            "tags": ("tag prefix", "default: 20", "1..200"),
            "file": ("repository-relative path", "whole file"),
            "tree": ("case-insensitive", "default: 60", "1..200"),
            "semconv": ("directory or file name", "default: 60", "1..100"),
            "package": ("package name", "latest"),
        }.items():
            with self.subTest(command=command):
                code, out, err = self.run_cli(command, "--help")
                self.assertEqual((code, err), (0, ""))
                help_text = " ".join(out.lower().split())
                for phrase in phrases:
                    self.assertIn(phrase, help_text)

    def test_upstream_diagnostics_unmatched_semconv_domain_fails(self):
        responses = [
            io.BytesIO(b'{"sha":"abc"}'),
            io.BytesIO(b'{"tree":[{"path":"model/http/spans.yaml","type":"blob"}]}'),
        ]
        with patch.object(u.urllib.request, "urlopen", side_effect=responses):
            code, out, err = self.run_cli(
                "semconv", "--ref", "v1.test", "--domain", "unmatched", "--term", "needle"
            )
        self.assertEqual((code, out), (1, ""))
        for phrase in (
            "open-telemetry/semantic-conventions",
            "v1.test",
            "unmatched",
            "tree --match",
        ):
            self.assertIn(phrase, err)

    def test_upstream_diagnostics_missing_npm_version_names_request(self):
        for version in ("1.2.3", ""):
            with (
                self.subTest(version=version),
                patch.object(
                    u.urllib.request,
                    "urlopen",
                    return_value=io.BytesIO(b'{"dist-tags":{"latest":"9"},"versions":{"9":{}}}'),
                ),
            ):
                code, out, err = self.run_cli("package", "npm", "sample-lib", "--version", version)
                self.assertEqual((code, out), (1, ""))
                for phrase in ("sample-lib", repr(version), "registry", "no fallback"):
                    self.assertIn(phrase, err)

    def test_upstream_diagnostics_rate_limit_suggests_retry(self):
        headers = Message()
        headers["X-RateLimit-Remaining"] = "0"
        with io.BytesIO(b"rate limited") as body:
            error = urllib.error.HTTPError(
                "https://example.invalid", 403, "Forbidden", headers, body
            )
            with patch.object(u.urllib.request, "urlopen", side_effect=error):
                code, out, err = self.run_cli(
                    "tree",
                    "--repo",
                    "open-telemetry/example",
                    "--ref",
                    "v1.test",
                    "--match",
                    "model",
                )
            self.assertTrue(body.closed, "the HTTP error response body was not closed")
        self.assertEqual((code, out), (1, ""))
        for phrase in ("open-telemetry/example", "v1.test", "rate limit", "wait"):
            self.assertIn(phrase, err)

    def test_containment_and_official_sources(self):
        for path in ["../secret", "/etc/passwd", "a/../../b", "a\\b"]:
            with self.assertRaises(ValueError):
                u.source_path(path)
        with self.assertRaises(ValueError):
            u.repository("attacker/opentelemetry")
        self.assertEqual(
            u.repository("open-telemetry/opentelemetry-go"),
            "open-telemetry/opentelemetry-go",
        )

    def test_ref_is_encoded_as_single_identifier(self):
        self.assertEqual(u.segment("sdk/v1.2.3"), "sdk%2Fv1.2.3")
        with self.assertRaises(ValueError):
            u.segment("-bad")

    def test_missing_ref_does_not_fallback(self):
        with patch.object(u, "get_json", side_effect=ValueError("not found")) as get:
            with self.assertRaises(ValueError):
                u.resolve("open-telemetry/opentelemetry-go", "v0.invalid")
            self.assertEqual(get.call_count, 1)

    def test_tag_resolves_to_commit_before_file(self):
        a = argparse.Namespace(
            command="file",
            repo="open-telemetry/opentelemetry-go",
            ref="v1.test",
            path="README.md",
            match=None,
        )
        with (
            patch.object(u, "get_json", return_value={"sha": "a" * 40}),
            patch.object(u, "fetch", return_value="evidence") as fetch,
        ):
            result = u.lookup(a)
            self.assertEqual(result["commit"], "a" * 40)
            self.assertIn("/" + "a" * 40 + "/", fetch.call_args.args[0])
            self.assertEqual(result["requested_ref"], "v1.test")

    def test_truncated_tree_is_not_complete_evidence(self):
        with (
            patch.object(u, "get_json", return_value={"truncated": True, "tree": []}),
            self.assertRaises(ValueError),
        ):
            u.tree("open-telemetry/x", "a" * 40)

    def test_snippets_are_bounded_and_numbered(self):
        result = u.snippets("\n".join("needle" for _ in range(100)), "needle", context=0, limit=3)
        self.assertEqual(len(result["matches"]), 3)
        self.assertEqual(result["matches"][0]["start_line"], 1)
        self.assertTrue(result["limited"])

    def test_package_version_does_not_silently_use_latest(self):
        a = argparse.Namespace(
            command="package",
            ecosystem="npm",
            name="@opentelemetry/api",
            version="missing",
        )
        with (
            patch.object(
                u,
                "get_json",
                return_value={"dist-tags": {"latest": "1"}, "versions": {"1": {}}},
            ),
            self.assertRaises(KeyError),
        ):
            u.lookup(a)

    def test_semconv_requires_narrow_domain(self):
        a = argparse.Namespace(
            command="semconv",
            repo="open-telemetry/semantic-conventions",
            ref="vtest",
            domain="http",
            term="route",
            max_files=2,
        )
        with (
            patch.object(u, "resolve", return_value="a" * 40),
            patch.object(u, "tree", return_value=["http/a.yaml", "http/b.yaml", "http/c.yaml"]),
            self.assertRaises(ValueError),
        ):
            u.lookup(a)

    def semconv_args(self, domain, **overrides):
        return argparse.Namespace(
            **{
                "command": "semconv",
                "repo": "open-telemetry/semantic-conventions",
                "ref": "vtest",
                "domain": domain,
                "term": "needle",
                "max_files": 30,
                **overrides,
            }
        )

    def searched_paths(self, paths, domain):
        with (
            patch.object(u, "resolve", return_value="a" * 40),
            patch.object(u, "tree", return_value=paths),
            patch.object(u, "fetch", return_value="needle"),
        ):
            return [hit["path"] for hit in u.lookup(self.semconv_args(domain))["data"]]

    def test_semconv_domain_is_a_path_component_not_a_substring(self):
        unrelated = [f"docs/mongodb-{i}/page.md" for i in range(40)]
        wanted = ["docs/db/sql.md", "docs/registry/attributes/db.md", "model/db/spans.yaml"]
        found = self.searched_paths([*wanted, *unrelated], "db")
        self.assertEqual(sorted(found), wanted)

    def test_semconv_domain_accepts_either_separator_and_skips_non_normative(self):
        found = self.searched_paths(
            [
                "model/gen-ai/spans.yaml",
                "docs/gen-ai/non-normative/tests/cases/case.yaml",
                "model/openai/spans.yaml",
            ],
            "gen_ai",
        )
        self.assertEqual(found, ["model/gen-ai/spans.yaml"])

    def test_semconv_domain_falls_back_to_substring(self):
        self.assertEqual(
            self.searched_paths(["model/aws/dynamodb-spans.yaml"], "dynamodb"),
            ["model/aws/dynamodb-spans.yaml"],
        )

    def test_semconv_output_is_bounded_and_says_what_was_left_out(self):
        wide = "\n".join("needle " + "x" * 2000 for _ in range(40))
        paths = [f"docs/db/{i}.md" for i in range(20)] + ["model/db/spans.yaml"]
        with (
            patch.object(u, "resolve", return_value="a" * 40),
            patch.object(u, "tree", return_value=paths),
            patch.object(u, "fetch", return_value=wide),
        ):
            result = u.lookup(self.semconv_args("db"))
        text = sum(len(s["text"]) for hit in result["data"] for s in hit["matches"])
        self.assertLessEqual(text, u.MAX_SNIPPET_CHARS)
        self.assertTrue(result["output_limited"])
        self.assertEqual(len(result["data"]), len(paths), "a matching file was dropped silently")
        self.assertEqual(result["data"][0]["path"], "model/db/spans.yaml")
        self.assertGreater(result["data"][-1]["snippets_omitted"], 0)

    def tags(self, names, prefix, limit=20):
        a = argparse.Namespace(
            command="tags",
            repo="open-telemetry/opentelemetry-go-contrib",
            prefix=prefix,
            limit=limit,
        )
        refs = [{"ref": f"refs/tags/{name}"} for name in names]
        with patch.object(u, "get_json", return_value=refs) as get:
            result = u.lookup(a)
        return result, get.call_args.args[0]

    def test_tags_are_ordered_by_version_not_by_text(self):
        result, url = self.tags(
            ["otelconf/v0.10.0", "otelconf/v0.27.0", "otelconf/v0.9.0"], "otelconf/v"
        )
        self.assertEqual(
            [t["tag"] for t in result["tags"]],
            ["otelconf/v0.27.0", "otelconf/v0.10.0", "otelconf/v0.9.0"],
        )
        self.assertIn("matching-refs/tags/otelconf/v", url)

    def test_tags_mark_prereleases_and_rank_them_below_the_release(self):
        result, _ = self.tags(["v1.47.0-rc.1", "v1.47.0", "v1.46.0", "v0.67b2"], "v")
        self.assertEqual(
            [(t["tag"], t["prerelease"]) for t in result["tags"]],
            [("v1.47.0", False), ("v1.47.0-rc.1", True), ("v1.46.0", False), ("v0.67b2", True)],
        )

    def test_tags_report_truncation_and_reject_an_unknown_prefix(self):
        result, _ = self.tags(["v1.0.0", "v1.1.0", "v1.2.0"], "v", limit=2)
        self.assertEqual((len(result["tags"]), result["total"], result["limited"]), (2, 3, True))
        with self.assertRaises(ValueError):
            self.tags([], "missing/v")


if __name__ == "__main__":
    unittest.main()
