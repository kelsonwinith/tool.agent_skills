#!/usr/bin/env python3
"""Validate a project's docs/ tree (or a drafted request doc) against documentation conventions.

Checks (see SKILL.md):
  1. Allowed root singletons under docs/: README.md, context.md, architecture.md.
     No unexpected loose markdown files sit directly in docs/.
  2. Subfolder documents live at docs/<subfolder>/<NNN>-<kebab-name>.md with unique 3-digit IDs.
  3. Feature documents (under docs/features/) have required headers, valid optional Mermaid blocks,
     conflict check section, and zero unfilled template placeholders.
  4. Bootstrap placeholder 001-example-feature.md must not remain alongside real feature specs.
  5. docs/README.md Features Index stays in 1:1 sync with docs/features/*.md.
  6. Relative markdown links across tracked docs/ resolve on disk, and active docs carry no stale
     references to deleted docs/features/<NNN>-*.md files.
  7. ADR documents (under docs/decisions/) carry zero unfilled template placeholders.
  8. With --request PATH, validates a newly drafted docs/requests/<NNN>-<kebab>.md summary.

Usage:
    python scripts/docs_lint.py [docs_dir] [--require-features]
    python scripts/docs_lint.py --request docs/requests/001-my-change.md

Exit code is 1 when any FAIL is reported, 0 otherwise.
"""

import argparse
import re
import sys
from pathlib import Path

SUBFOLDER_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FILENAME_RE = re.compile(r"^(\d{3})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")
VERSION_RE = re.compile(r"^\*\*Document Version\*\*:\s*\S+", re.MULTILINE)
STATUS_RE = re.compile(r"^\*\*Status\*\*:\s*(Draft|Active)\b", re.MULTILINE)
MERMAID_FENCE_RE = re.compile(r"```mermaid\b", re.MULTILINE)
MERMAID_VALID_RE = re.compile(r"```mermaid\s+(flowchart|graph|sequenceDiagram|stateDiagram)", re.MULTILINE)
FENCED_BLOCK_RE = re.compile(r"```[\s\S]*?```")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FEATURE_PATH_REF_RE = re.compile(r"\b(?:docs/)?features/(\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*\.md)\b")

UNFILLED_FEATURE_PLACEHOLDER_RE = re.compile(
    r"\[(?:"
    r"1-2 sentence summary of what this feature achieves|"
    r"Explicit non-goals and excluded behaviors|"
    r"Primary functional requirement|"
    r"Secondary requirement or (?:state transition )?constraint|"
    r"Edge case, error/empty state, or auth/permission boundary|"
    r"Referenced `context\.md` terms/invariants \(`INV-\*`\) and data models|"
    r"List related features under docs/features/(?: or `None`)?|"
    r"Verify no contradictory business rules or state conflicts(?:, or document cascade resolution)?"
    r")\]"
)

UNFILLED_ADR_PLACEHOLDER_RE = re.compile(
    r"\[(?:"
    r"What problem are we solving\?[^\]]*|"
    r"What is the change/choice being made\?[^\]]*|"
    r"Description and why it was rejected|"
    r"Benefits, simplifications, performance improvements|"
    r"Complexity, migration cost, limitations"
    r")\]"
)

UNFILLED_REQUEST_PLACEHOLDER_RE = re.compile(
    r"\[(?:"
    r"Refactor / Rename \| Update Existing Feature \| New Feature \| Remove Feature|"
    r"1-2 sentence plain summary of the requested change[^\]]*|"
    r"Explicit exclusions agreed during alignment[^\]]*|"
    r"Feature / (?:Rule / Term / Model|Term / Code Area)|"
    r"Existing state or None|"
    r"Proposed state|"
    r"e\.g\. `docs/features/\.\.\.`[^\]]*|"
    r"Key grilling answers, error/empty/auth handling[^\]]*|"
    r"List checked `docs/features/\*\.md`[^\]]*|"
    r"No conflicts (?:\| Cascading updates listed in Comparison Table above|/ Updated matching docs on approval)"
    r")\]"
)

UNFILLED_GENERIC_PLACEHOLDER_RE = re.compile(r"\[Description of [^\]]+\]")

EXTERNAL_SCHEMES = ("http://", "https://", "mailto:", "tel:", "file://", "conversation://")
ALLOWED_ROOT_FILES = {"readme.md", "context.md", "architecture.md", "summary.md"}
HEADER_EXEMPT_SUBFOLDERS = {"context", "decisions"}


def check_links_and_refs(path: Path, docs_dir: Path, rel: Path, text: str, check_feature_mentions: bool):
    failures = []
    stripped_fences = FENCED_BLOCK_RE.sub("", text)
    stripped_code = INLINE_CODE_RE.sub("", stripped_fences)

    for match in MD_LINK_RE.finditer(stripped_code):
        raw_target = match.group(1).strip()
        if not raw_target or raw_target.startswith("#") or raw_target.lower().startswith(EXTERNAL_SCHEMES):
            continue
        clean_target = raw_target.split("#", 1)[0].split("?", 1)[0]
        if not clean_target:
            continue
        target_path = (path.parent / clean_target).resolve()
        if not target_path.exists():
            failures.append(
                f"{docs_dir}/{rel}: broken relative link '{raw_target}' (target does not exist)"
            )

    if check_feature_mentions:
        seen_missing = set()
        for match in FEATURE_PATH_REF_RE.finditer(stripped_fences):
            fname = match.group(1)
            if fname not in seen_missing and not (docs_dir / "features" / fname).is_file():
                seen_missing.add(fname)
                failures.append(
                    f"{docs_dir}/{rel}: stale reference to missing feature spec 'features/{fname}'"
                )

    return failures


def lint_request_file(request_path: Path):
    failures = []
    warnings = []

    if not request_path.is_file():
        return [f"{request_path}: request file not found"], []

    if not FILENAME_RE.match(request_path.name):
        failures.append(
            f"{request_path}: filename must be <NNN>-<kebab-name>.md (3-digit number, lowercase kebab-case)"
        )

    text = request_path.read_text(encoding="utf-8", errors="replace")

    if "## 1. Overview" not in text:
        failures.append(f"{request_path}: missing '## 1. Overview' section")
    if "## 2. Comparison Table" not in text:
        failures.append(f"{request_path}: missing '## 2. Comparison Table' section")
    if "Conflict" not in text:
        failures.append(f"{request_path}: missing conflict audit section")
    if UNFILLED_REQUEST_PLACEHOLDER_RE.search(text):
        failures.append(f"{request_path}: contains unfilled template placeholder(s) from new_doc.py")

    for block in re.findall(r"```mermaid\b([\s\S]*?)```", text):
        first_lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not first_lines or not re.match(r"^(flowchart|graph|sequenceDiagram|stateDiagram)\b", first_lines[0]):
            failures.append(
                f"{request_path}: mermaid block must start with flowchart, graph, sequenceDiagram, or stateDiagram"
            )

    return failures, warnings


def lint(docs_dir: Path, require_features: bool = False):
    failures = []
    warnings = []

    if not docs_dir.is_dir():
        return [f"{docs_dir}: not a directory"], []

    readme_path = docs_dir / "README.md"
    if not readme_path.exists():
        warnings.append(f"{docs_dir}/README.md: missing docs index (recommended)")

    numbers = {}  # subfolder -> {number: filename}

    for path in sorted(docs_dir.rglob("*.md")):
        rel = path.relative_to(docs_dir)
        parts = rel.parts

        # Root file under docs/
        if len(parts) == 1:
            if rel.name.lower() in ALLOWED_ROOT_FILES:
                text = path.read_text(encoding="utf-8", errors="replace")
                failures.extend(check_links_and_refs(path, docs_dir, rel, text, check_feature_mentions=True))
                continue
            failures.append(
                f"{docs_dir}/{rel}: unrecognized file directly under docs/ — only README.md, "
                f"context.md, and architecture.md belong at the root. Move features into docs/features/."
            )
            continue

        if len(parts) != 2:
            failures.append(f"{docs_dir}/{rel}: expected docs/<subfolder>/<NNN>-<name>.md")

        subfolder, filename = parts[0], parts[-1]

        # Ignore requests history folder (gitignored, human reference only)
        if subfolder == "requests":
            continue

        if not SUBFOLDER_RE.match(subfolder):
            failures.append(f"{docs_dir}/{rel}: subfolder '{subfolder}' is not kebab-case")

        match = FILENAME_RE.match(filename)
        if not match:
            failures.append(
                f"{docs_dir}/{rel}: filename must be <NNN>-<kebab-name>.md "
                f"(3-digit number, lowercase kebab-case)"
            )
            continue

        number = match.group(1)
        numbers.setdefault(subfolder, {})
        if number in numbers[subfolder]:
            failures.append(
                f"{docs_dir}/{rel}: number {number} already used by "
                f"{numbers[subfolder][number]} in '{subfolder}/'"
            )
        else:
            numbers[subfolder][number] = filename

        text = path.read_text(encoding="utf-8", errors="replace")
        failures.extend(
            check_links_and_refs(
                path,
                docs_dir,
                rel,
                text,
                check_feature_mentions=(subfolder != "decisions"),
            )
        )

        # Feature-specific checks
        if subfolder == "features":
            if not VERSION_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: missing '**Document Version**: X.Y.Z' header")
            if not STATUS_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: missing '**Status**: Draft|Active' header")
            if MERMAID_FENCE_RE.search(text) and not MERMAID_VALID_RE.search(text):
                warnings.append(f"{docs_dir}/{rel}: mermaid block should use flowchart, graph, sequenceDiagram, or stateDiagram")
            if "conflict" not in text.lower():
                warnings.append(f"{docs_dir}/{rel}: missing a cross-feature conflict/overlap check section")
            if UNFILLED_FEATURE_PLACEHOLDER_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: contains unfilled template placeholder(s) from new_doc.py")

        elif subfolder == "decisions":
            if UNFILLED_ADR_PLACEHOLDER_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: contains unfilled ADR template placeholder(s) from new_doc.py")

        elif subfolder not in HEADER_EXEMPT_SUBFOLDERS:
            if not VERSION_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: missing '**Document Version**: X.Y.Z' header")
            if not STATUS_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: missing '**Status**: Draft|Active' header")
            if UNFILLED_GENERIC_PLACEHOLDER_RE.search(text):
                failures.append(f"{docs_dir}/{rel}: contains unfilled template placeholder(s) from new_doc.py")

    feature_files = sorted(numbers.get("features", {}).values())

    # Disallow leftover 001-example-feature.md once real features exist
    if len(feature_files) > 1 and "001-example-feature.md" in feature_files:
        failures.append(
            f"{docs_dir}/features/001-example-feature.md: leftover bootstrap placeholder alongside real "
            f"feature specs — delete 001-example-feature.md and remove its row from {docs_dir}/README.md"
        )

    # Enforce 1:1 README.md Features Index sync when features exist
    if feature_files:
        if not readme_path.exists():
            failures.append(
                f"{docs_dir}/README.md: missing docs index required to list docs/features/ specifications"
            )
        else:
            readme_text = readme_path.read_text(encoding="utf-8", errors="replace")
            for fname in feature_files:
                if f"features/{fname}" not in readme_text:
                    failures.append(
                        f"{docs_dir}/README.md: Features Index is missing entry for 'features/{fname}'"
                    )

    if require_features:
        non_example = [f for f in feature_files if f != "001-example-feature.md"]
        if not non_example:
            failures.append(
                f"{docs_dir}/features: no real feature specifications found "
                f"(create or update docs/features/<NNN>-<kebab>.md)"
            )

    return failures, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("docs_dir", nargs="?", default="docs", help="path to the docs directory (default: docs)")
    parser.add_argument(
        "--require-features",
        action="store_true",
        help="fail if docs/features/ has no real feature specification (ignores 001-example-feature.md)",
    )
    parser.add_argument(
        "--request",
        default=None,
        help="validate a specific docs/requests/<NNN>-<kebab>.md file for required sections and unfilled placeholders",
    )
    args = parser.parse_args()

    if args.request:
        target = Path(args.request)
        failures, warnings = lint_request_file(target)
        label = target
    else:
        docs_dir = Path(args.docs_dir)
        failures, warnings = lint(docs_dir, require_features=args.require_features)
        label = docs_dir

    for warn in warnings:
        print(f"WARN  {warn}")
    for fail in failures:
        print(f"FAIL  {fail}")

    if failures:
        print(f"\n{len(failures)} failure(s) found.", file=sys.stderr)
        return 1

    print(f"PASS  {label} meets documentation conventions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
