"""Bounded public upstream lookup. JSON output always includes source provenance."""

import argparse
import datetime
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

MAX_BYTES = 8 * 1024 * 1024
MAX_SNIPPET_CHARS = 30_000
MAX_LIMIT = 200
MAX_SEMCONV_FILES = 100
SNIPPET_CONTEXT = 5
SNIPPET_LIMIT = 12


def require_python(version=sys.version_info):
    if tuple(version[:2]) < (3, 15):
        sys.exit(
            "upstream.py needs Python 3.15 or newer. Start it with scripts/upstream.sh, "
            "or install 3.15 with 'brew install python@3.15' or 'uv python install 3.15'."
        )


require_python()


def fetch(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "otel-instrumentation-skills", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        # urlopen raised before the response context could close the error body.
        error.close()
        raise
    if len(raw) > MAX_BYTES:
        raise ValueError("Source exceeds 8 MiB bound; select a narrower source")
    return raw.decode("utf-8")


def get_json(url):
    return json.loads(fetch(url))


def repository(value):
    if not re.fullmatch(r"(open-telemetry|ollygarden|dash0hq)/[A-Za-z0-9_.-]+", value):
        raise ValueError(
            "Use an identified official open-telemetry repository or the recorded synthesis upstream"
        )
    return value


def segment(value):
    if not value or value.startswith("-") or "\n" in value or "\r" in value:
        raise ValueError("Empty or unsafe identifier")
    return urllib.parse.quote(value, safe="")


def source_path(value):
    if value.startswith("/") or ".." in value.split("/") or "\\" in value:
        raise ValueError("Source path must stay inside the repository")
    return urllib.parse.quote(value, safe="/")


def resolve(repo, ref):
    url = f"https://api.github.com/repos/{repository(repo)}/commits/{segment(ref)}"
    data = get_json(url)
    return data["sha"]


def tree(repo, commit):
    data = get_json(f"https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1")
    if data.get("truncated"):
        raise ValueError("GitHub tree is truncated; use a narrower tagged checkout")
    return [x["path"] for x in data["tree"] if x["type"] == "blob"]


def snippets(content, term, context=SNIPPET_CONTEXT, limit=SNIPPET_LIMIT):
    lines = content.splitlines()
    hits = [i for i, line in enumerate(lines) if term.casefold() in line.casefold()]
    result = []
    end = -1
    for i in hits:
        if i <= end:
            continue
        start, end = max(0, i - context), min(len(lines) - 1, i + context)
        result.append(
            {
                "start_line": start + 1,
                "end_line": end + 1,
                "text": "\n".join(lines[start : end + 1]),
            }
        )
        if len(result) == limit:
            break
    return {
        "matches": result,
        "total_matching_lines": len(hits),
        "limited": len(hits) > limit,
        "limitation": "Text search, not a resolved semantic registry or exhaustive emission analysis",
    }


def domain_paths(paths, domain):
    """Files whose directory or file name is the domain; substring only when none is."""

    def names(path):
        return path.casefold().replace("_", "-").rsplit(".", 1)[0].split("/")

    wanted = domain.casefold().replace("_", "-")
    paths = [
        p for p in paths if p.endswith((".yaml", ".yml", ".md")) and "non-normative" not in names(p)
    ]
    exact = [p for p in paths if wanted in names(p)]
    selected = exact or [p for p in paths if wanted in "/".join(names(p))]
    # The model is the definition; docs are rendered from it.
    return sorted(selected, key=lambda p: (not p.startswith("model/"), p))


def bound_output(entries, budget):
    """Spend one character budget in order; report, never hide, what did not fit."""
    limited = False
    for entry in entries:
        kept = []
        for snippet in entry["matches"]:
            if len(snippet["text"]) > budget:
                budget = 0
                break
            budget -= len(snippet["text"])
            kept.append(snippet)
        entry["snippets_omitted"] = len(entry["matches"]) - len(kept)
        entry["matches"] = kept
        limited = limited or entry["snippets_omitted"] > 0
    return limited


def version_key(tag, prefix):
    """Order by numeric version in the trailing segment, with prereleases below the release."""
    tail = tag.removeprefix(prefix).rsplit("/", 1)[-1].rsplit("@", 1)[-1]
    found = (
        re.fullmatch(r"v?(\d+(?:\.\d+)*)(.*)", tail)
        or re.match(r"^(?:.*?[-_])?v?(\d+\.\d+(?:\.\d+)*)(.*)", tail)
        or re.search(r"(\d+(?:\.\d+)*)(.*)", tail)
    )
    if not found:
        return ((), 0, "", ())
    suffix = found[2]
    return (
        tuple(int(n) for n in found[1].split(".")),
        int(not suffix),
        re.sub(r"\d+", "", suffix),
        tuple(int(n) for n in re.findall(r"\d+", suffix)),
    )


def escape_go(value):
    return "".join("!" + c.lower() if c.isupper() else c for c in value)


def _mod_tokens(line):
    """Split one go.mod line into tokens outside comments and report an inline indirect marker."""
    tokens = []
    indirect = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch.isspace():
            i += 1
        elif ch == "/" and i + 1 < n and line[i + 1] == "/":
            indirect = bool(re.match(r"//\s*indirect(?:\s|$)", line[i:]))
            break
        elif ch in ('"', "`"):
            quote = ch
            i += 1
            start = i
            while i < n and line[i] != quote:
                if quote == '"' and line[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
            tokens.append(line[start:i])
            if i < n:
                i += 1
        elif ch in ("(", ")"):
            tokens.append(ch)
            i += 1
        else:
            start = i
            while i < n and not line[i].isspace() and line[i] not in ("(", ")"):
                if line[i] == "/" and i + 1 < n and line[i + 1] == "/":
                    break
                i += 1
            tokens.append(line[start:i])
    return tokens, indirect


def parse_go_mod(text):
    """Extract the Go version floor and require entries from a go.mod file."""
    go_version = None
    requires = []
    block = None
    for line in text.splitlines():
        tokens, indirect = _mod_tokens(line)
        if not tokens:
            continue
        if block is not None:
            if tokens[0] == ")":
                block = None
                continue
            if block == "require" and len(tokens) >= 2:
                requires.append({"module": tokens[0], "version": tokens[1], "indirect": indirect})
            continue
        directive = tokens[0]
        if len(tokens) >= 2 and tokens[1] == "(":
            if tokens[-1] != ")":
                block = directive
            elif directive == "require" and len(tokens) >= 5:
                requires.append({"module": tokens[2], "version": tokens[3], "indirect": indirect})
        elif directive == "go" and len(tokens) >= 2:
            go_version = tokens[1]
        elif directive == "require" and len(tokens) >= 3:
            requires.append({"module": tokens[1], "version": tokens[2], "indirect": indirect})
    return {"go": go_version, "require": requires}


def lookup(args):
    result = {
        "retrieved_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "cache": "none; live fetch",
    }
    if args.command == "package":
        name = args.name
        if args.ecosystem == "npm":
            pkg = segment(name)
            dist_tags_url = f"https://registry.npmjs.org/-/package/{pkg}/dist-tags"
            if args.version is None:
                dist_tags = get_json(dist_tags_url)
                version = dist_tags["latest"]
            else:
                dist_tags = None
                version = args.version
            url = f"https://registry.npmjs.org/{pkg}/{segment(version)}"
            selected = get_json(url)
            if not isinstance(selected, dict) or selected.get("version") != version:
                raise KeyError(version)
            if dist_tags is None:
                dist_tags = get_json(dist_tags_url)
            payload = {
                k: selected.get(k)
                for k in [
                    "name",
                    "version",
                    "engines",
                    "dependencies",
                    "peerDependencies",
                    "deprecated",
                    "repository",
                ]
            }
            payload["dist-tags"] = dist_tags
        elif args.ecosystem == "pypi":
            url = (
                "https://pypi.org/pypi/"
                + segment(name)
                + ("/" + segment(args.version) if args.version is not None else "")
                + "/json"
            )
            info = get_json(url)["info"]
            payload = {
                k: info.get(k)
                for k in [
                    "name",
                    "version",
                    "requires_python",
                    "requires_dist",
                    "project_urls",
                ]
            }
        else:
            escaped = escape_go(name)
            if not re.fullmatch(r"[a-z0-9!./_-]+", escaped) or ".." in escaped.split("/"):
                raise ValueError("Invalid Go module")
            if args.version is not None:
                segment(args.version)
                version_path = urllib.parse.quote(escape_go(args.version), safe="!")
                url = f"https://proxy.golang.org/{escaped}/@v/{version_path}.info"
            else:
                url = f"https://proxy.golang.org/{escaped}/@latest"
            info = get_json(url)
            resolved_version = (
                info["Version"] if args.version is None else info.get("Version", args.version)
            )
            segment(resolved_version)
            mod_url = (
                f"https://proxy.golang.org/{escaped}/@v/"
                + urllib.parse.quote(escape_go(resolved_version), safe="!")
                + ".mod"
            )
            mod_data = parse_go_mod(fetch(mod_url))
            payload = {**info, **mod_data, "mod_source": mod_url}
        return {
            **result,
            "source": url,
            "data": payload,
            "compatibility": "not validated",
        }
    repo = repository(args.repo)
    if args.command == "release":
        suffix = "tags/" + segment(args.tag) if args.tag is not None else "latest"
        url = f"https://api.github.com/repos/{repo}/releases/{suffix}"
        data = get_json(url)
        return {
            **result,
            "source": url,
            "repository": repo,
            "data": {
                k: data.get(k)
                for k in ["tag_name", "published_at", "prerelease", "html_url", "body"]
            },
            "limitation": "Repository release is not every independent package/module release",
        }
    if args.command == "tags":
        prefix = args.prefix
        url = f"https://api.github.com/repos/{repo}/git/matching-refs/tags/{source_path(prefix)}"
        names = [x["ref"].removeprefix("refs/tags/") for x in get_json(url)]
        if not names:
            raise ValueError(f"No tag in {repo} starts with {prefix}")
        names.sort(key=lambda name: version_key(name, prefix), reverse=True)
        return {
            **result,
            "source": url,
            "repository": repo,
            "tags": [
                {"tag": name, "prerelease": version_key(name, prefix)[1] == 0}
                for name in names[: args.limit]
            ],
            "total": len(names),
            "limited": len(names) > args.limit,
            "limitation": "A tag proves neither a published artifact nor compatibility",
        }
    commit = resolve(repo, args.ref)
    result.update(repository=repo, requested_ref=args.ref, commit=commit)
    if args.command == "file":
        url = f"https://raw.githubusercontent.com/{repo}/{commit}/{source_path(args.path)}"
        content = fetch(url)
        return {
            **result,
            "source": url,
            "data": snippets(content, args.match) if args.match else content,
        }
    paths = tree(repo, commit)
    if args.command == "tree":
        selected = [p for p in paths if args.match.casefold() in p.casefold()]
        return {
            **result,
            "source": f"https://github.com/{repo}/tree/{commit}",
            "paths": selected[: args.limit],
            "total": len(selected),
            "limited": len(selected) > args.limit,
        }
    # Caller selects a narrow domain before content search. Ref is required, never silently latest.
    paths = domain_paths(paths, args.domain)
    if not paths:
        raise ValueError("No semantic-convention files match the domain")
    if len(paths) > args.max_files:
        raise ValueError(
            f"{len(paths)} files match, exceeding --max-files={args.max_files}; "
            f"narrow --domain or raise --max-files (up to {MAX_SEMCONV_FILES})"
        )
    matches = []
    for path in paths:
        url = f"https://raw.githubusercontent.com/{repo}/{commit}/{source_path(path)}"
        hits = snippets(fetch(url), args.term)
        if hits["matches"]:
            matches.append({"source": url, "path": path, **hits})
    limited = bound_output(matches, MAX_SNIPPET_CHARS)
    return {
        **result,
        "files_searched": len(paths),
        "output_limited": limited,
        "data": matches,
        "limitation": "Bounded text lookup. Follow referenced definitions and read group context before applying.",
    }


def lookup_failure(args, error):
    if args.command == "package":
        version = "latest" if args.version is None else repr(args.version)
        target = f"{args.ecosystem} package {args.name!r} version {version}"
        next_step = "Verify the package name and version in its registry."
    else:
        target = f"repository {args.repo!r}"
        next_step = "Verify the exact ref against the tagged source."
        match args.command:
            case "release":
                tag = "latest" if args.tag is None else repr(args.tag)
                target += f" release {tag}"
                next_step = "Check the repository's published releases for the tag."
            case "tags":
                target += f" tag prefix {args.prefix!r}"
                next_step = "Check the repository's tags for the module's exact tag prefix."
            case _:
                target += f" at ref {args.ref!r}"
                if args.command == "file":
                    target += f" path {args.path!r}"
                    next_step = "Verify the exact ref and path against the tagged source."
                elif args.command == "semconv":
                    target += f" domain {args.domain!r}"
                    next_step = (
                        "Verify the ref, then use tree --match to find a domain at that ref."
                    )

    if isinstance(error, urllib.error.HTTPError):
        headers = error.headers
        if error.code == 429 or (
            error.code == 403
            and headers is not None
            and (headers.get("X-RateLimit-Remaining") == "0" or headers.get("Retry-After"))
        ):
            reason = f"Upstream rate limit (HTTP {error.code})"
            next_step = "You can wait for the limit to reset before retrying, or consult the exact tagged source."
        elif error.code == 403:
            reason = "Upstream denied the request (HTTP 403)"
            next_step = f"If rate-limited, wait before retrying. {next_step}"
        else:
            reason = f"Upstream returned HTTP {error.code}"
    elif isinstance(error, OSError):
        reason = "Could not read the upstream source"
        next_step = "Check network access and retry."
    elif isinstance(error, (KeyError, json.JSONDecodeError, UnicodeError)):
        reason = "Upstream did not return the requested data"
    else:
        reason = str(error)
    return f"Lookup failed for {target}; no fallback version selected: {reason}. {next_step}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    descriptions = {
        "release": "Read repository release notes.",
        "tags": "List tags in descending version order.",
        "file": "Read a file at an exact ref.",
        "tree": "Find paths in a repository at an exact ref.",
        "semconv": "Search semantic-convention files in a domain at an exact ref.",
        "package": "Read package metadata from its public registry.",
    }
    snippet_help = f"up to {SNIPPET_LIMIT} snippets per file with {SNIPPET_CONTEXT} context lines"
    limit_help = f"Maximum results (1..{MAX_LIMIT}; default: %(default)s)."
    for name, description in descriptions.items():
        p = sub.add_parser(
            name,
            help=description,
            description=description,
            epilog=f"Each upstream response is limited to {MAX_BYTES // (1024 * 1024)} MiB.",
        )
        if name == "package":
            p.add_argument("ecosystem", choices=["go", "pypi", "npm"], help="Registry to query.")
            p.add_argument("name", help="Package name, or module path for Go.")
            p.add_argument("--version", help="Exact package version (default: registry latest).")
            continue
        repo_help = "Official or recorded synthesis GitHub repository in OWNER/REPO form"
        if name == "semconv":
            repo_help += " (default: %(default)s)"
        p.add_argument(
            "--repo",
            default="open-telemetry/semantic-conventions" if name == "semconv" else None,
            required=name != "semconv",
            help=repo_help + ".",
        )
        if name == "release":
            p.add_argument("--tag", help="Exact release tag (default: latest release).")
        elif name == "tags":
            p.add_argument(
                "--prefix", required=True, help="Tag prefix, such as a module path and v."
            )
            p.add_argument("--limit", type=int, default=20, help=limit_help)
        else:
            p.add_argument("--ref", required=True, help="Exact tag or commit to resolve and read.")
        if name == "file":
            p.add_argument("--path", required=True, help="Repository-relative path to the file.")
            p.add_argument(
                "--match", help=f"Case-insensitive text; {snippet_help} (default: whole file)."
            )
        if name == "tree":
            p.add_argument("--match", required=True, help="Case-insensitive substring in the path.")
            p.add_argument("--limit", type=int, default=60, help=limit_help)
        if name == "semconv":
            p.add_argument(
                "--domain", required=True, help="Directory or file name, then substring."
            )
            p.add_argument(
                "--term",
                required=True,
                help=f"Case-insensitive text; {snippet_help}, {MAX_SNIPPET_CHARS:,} characters in total.",
            )
            p.add_argument(
                "--max-files",
                type=int,
                default=60,
                help=f"Maximum files to search (1..{MAX_SEMCONV_FILES}; default: %(default)s).",
            )
    args = parser.parse_args()
    try:
        if hasattr(args, "limit") and not 1 <= args.limit <= MAX_LIMIT:
            raise ValueError(f"--limit must be 1..{MAX_LIMIT}")
        if hasattr(args, "max_files") and not 1 <= args.max_files <= MAX_SEMCONV_FILES:
            raise ValueError(f"--max-files must be 1..{MAX_SEMCONV_FILES}")
        print(json.dumps(lookup(args), indent=2))
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, lookup_failure(args, error))


if __name__ == "__main__":
    main()
