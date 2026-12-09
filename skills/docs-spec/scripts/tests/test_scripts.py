#!/usr/bin/env python3
"""Regression tests for the bundled documentation scripts.

Run:  python scripts/tests/test_scripts.py
Uses only the standard library (unittest + subprocess)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent


def run(script, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
    )


def fill_feature_placeholders(text: str) -> str:
    return (
        text.replace("[1-2 sentence summary of what this feature achieves]", "Handles user authentication.")
        .replace("[Explicit non-goals and excluded behaviors]", "OAuth social login is out of scope.")
        .replace("[Primary functional requirement]", "Users authenticate via signed JWTs.")
        .replace("[Secondary requirement or state transition constraint]", "Tokens expire after 24 hours.")
        .replace("[Edge case, error/empty state, or auth/permission boundary]", "Locked users receive 403 Forbidden.")
        .replace("[Referenced `context.md` terms/invariants (`INV-*`) and data models]", "Uses `User` and `INV-001`.")
        .replace("[List related features under docs/features/ or `None`]", "None.")
        .replace(
            "[Verify no contradictory business rules or state conflicts, or document cascade resolution]",
            "No conflicts identified.",
        )
    )


def fill_request_placeholders(text: str) -> str:
    return (
        text.replace("[Refactor / Rename | Update Existing Feature | New Feature | Remove Feature]", "New Feature")
        .replace("[1-2 sentence plain summary of the requested change]", "Add JWT user authentication.")
        .replace(
            "[Explicit exclusions agreed during alignment, or `N/A (code-only refactor)`]",
            "Social login excluded.",
        )
        .replace("[Feature / Rule / Term / Model]", "Authentication")
        .replace("[Existing state or None]", "None")
        .replace("[Proposed state]", "JWT auth flow")
        .replace(
            "[e.g. `docs/features/...`, `docs/context.md`, or `None (code-only refactor)`]",
            "Create `docs/features/001-auth.md`",
        )
        .replace(
            "[Key grilling answers, error/empty/auth handling, or `N/A (unambiguous internal refactor)`]",
            "403 for locked users; 24h token TTL.",
        )
        .replace(
            "[List checked `docs/features/*.md`, `docs/context.md` (`INV-*`), `docs/architecture.md`, `docs/decisions/*.md`, and code modules]",
            "Checked `docs/context.md` and `docs/architecture.md`.",
        )
        .replace(
            "[No conflicts | Cascading updates listed in Comparison Table above]",
            "No conflicts",
        )
    )


class InitAndLintTests(unittest.TestCase):
    def test_init_creates_tree_and_strict_lints_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            result = run("init_docs.py", "--docs", str(docs), "--project-name", "Orders")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((docs / "README.md").exists())
            self.assertTrue((docs / "context.md").exists())
            self.assertTrue((docs / "architecture.md").exists())
            self.assertTrue((docs / "features/001-example-feature.md").exists())
            self.assertTrue((docs / "decisions").is_dir())
            self.assertTrue((docs / "requests").is_dir())
            gitignore = docs / ".gitignore"
            self.assertTrue(gitignore.exists())
            self.assertIn("requests/", gitignore.read_text())

            # Historical request files (even containing avoided terms) are ignored by docs_lint & glossary_lint
            (docs / "requests/001-req.md").write_text("# Request 001\nOld term: Client customer account\n")

            lint = run("docs_lint.py", str(docs))
            self.assertEqual(lint.returncode, 0, lint.stdout + lint.stderr)

            # init_docs tree passes glossary_lint --scan docs --strict with zero failures or warnings
            g_lint = run("glossary_lint.py", str(docs / "context.md"), "--scan", str(docs), "--strict")
            self.assertEqual(g_lint.returncode, 0, g_lint.stdout + g_lint.stderr)
            self.assertNotIn("WARN", g_lint.stdout)

            # --require-features fails when only 001-example-feature.md exists
            req_lint = run("docs_lint.py", str(docs), "--require-features")
            self.assertEqual(req_lint.returncode, 1)
            self.assertIn("no real feature specifications found", req_lint.stdout)

    def test_docs_lint_flags_unauthorized_root_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            docs.mkdir()
            (docs / "loose.md").write_text("# Loose\n")
            lint = run("docs_lint.py", str(docs))
            self.assertEqual(lint.returncode, 1)
            self.assertIn("unrecognized file directly under docs/", lint.stdout)

    def test_docs_lint_allows_standard_root_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            docs.mkdir()
            (docs / "README.md").write_text("# Readme\n")
            (docs / "context.md").write_text("# Context\n")
            (docs / "architecture.md").write_text("# Architecture\n")
            lint = run("docs_lint.py", str(docs))
            self.assertEqual(lint.returncode, 0, lint.stdout + lint.stderr)

    def test_docs_lint_catches_broken_links_stale_refs_and_index_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            run("init_docs.py", "--docs", str(docs))

            # Leaving 001-example-feature.md alongside a real feature fails
            run("new_doc.py", "features", "auth", "--docs", str(docs), "--status", "Active")
            auth_2 = docs / "features/002-auth.md"
            auth_2.write_text(fill_feature_placeholders(auth_2.read_text()))
            leftover_lint = run("docs_lint.py", str(docs))
            self.assertEqual(leftover_lint.returncode, 1)
            self.assertIn("leftover bootstrap placeholder", leftover_lint.stdout)
            self.assertIn("Features Index is missing entry for 'features/002-auth.md'", leftover_lint.stdout)

            # Delete 001-example-feature.md without updating README.md -> broken link fail
            (docs / "features/001-example-feature.md").unlink()
            broken_readme_lint = run("docs_lint.py", str(docs))
            self.assertEqual(broken_readme_lint.returncode, 1)
            self.assertIn("broken relative link 'features/001-example-feature.md'", broken_readme_lint.stdout)

            # Update README.md properly -> passes cleanly!
            readme = docs / "README.md"
            readme.write_text(
                readme.read_text().replace(
                    "| 001 | [Example Feature](features/001-example-feature.md) | Yes | Resolved |",
                    "| 002 | [Auth](features/002-auth.md) | Yes | Resolved |",
                )
            )
            ok_lint = run("docs_lint.py", str(docs), "--require-features")
            self.assertEqual(ok_lint.returncode, 0, ok_lint.stdout + ok_lint.stderr)

            # Add stale inline reference to deleted feature inside 002-auth.md -> fails
            auth_2.write_text(auth_2.read_text() + "\nSee `docs/features/099-deleted.md` for details.\n")
            stale_lint = run("docs_lint.py", str(docs))
            self.assertEqual(stale_lint.returncode, 1)
            self.assertIn("stale reference to missing feature spec 'features/099-deleted.md'", stale_lint.stdout)


class NewDocTests(unittest.TestCase):
    def test_allocates_sequential_numbers_and_validates_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            run("init_docs.py", "--docs", str(docs))
            # Remove starter placeholder first as instructed in SKILL.md
            (docs / "features/001-example-feature.md").unlink()

            for name in ("auth", "checkout"):
                result = run("new_doc.py", "features", name, "--docs", str(docs), "--status", "Active")
                self.assertEqual(result.returncode, 0, result.stderr)
            feature_files = sorted(p.name for p in (docs / "features").glob("*.md"))
            self.assertEqual(feature_files, ["001-auth.md", "002-checkout.md"])

            feature_text = (docs / "features/001-auth.md").read_text()
            self.assertIn("**Document Version**", feature_text)
            self.assertIn("**Out of Scope**", feature_text)
            self.assertIn("**EC-001**", feature_text)
            self.assertIn("```mermaid", feature_text)
            self.assertIn("Conflict & Overlap Check", feature_text)

            # Sync README index
            readme = docs / "README.md"
            readme.write_text(
                readme.read_text().replace(
                    "| 001 | [Example Feature](features/001-example-feature.md) | Yes | Resolved |",
                    "| 001 | [Auth](features/001-auth.md) | Yes | Resolved |\n"
                    "| 002 | [Checkout](features/002-checkout.md) | Yes | Resolved |",
                )
            )

            # Unfilled template placeholders fail docs_lint until filled in
            unfilled_lint = run("docs_lint.py", str(docs), "--require-features")
            self.assertEqual(unfilled_lint.returncode, 1)
            self.assertIn("unfilled template placeholder", unfilled_lint.stdout)

            # Filling placeholders makes --require-features pass
            for fname in ("001-auth.md", "002-checkout.md"):
                fp = docs / "features" / fname
                fp.write_text(fill_feature_placeholders(fp.read_text()))
            filled_lint = run("docs_lint.py", str(docs), "--require-features")
            self.assertEqual(filled_lint.returncode, 0, filled_lint.stdout + filled_lint.stderr)

            # Default requests template omits Flow Comparison and fails --request lint until filled
            req_refactor = run("new_doc.py", "requests", "rename-order-vars", "--docs", str(docs))
            self.assertEqual(req_refactor.returncode, 0, req_refactor.stderr)
            req_path = docs / "requests/001-rename-order-vars.md"
            refactor_text = req_path.read_text()
            self.assertIn("## 2. Comparison Table", refactor_text)
            self.assertIn("Resolved Gaps, Edge Cases & Conflict Audit", refactor_text)
            self.assertNotIn("Flow Comparison", refactor_text)
            self.assertNotIn("```mermaid", refactor_text)

            unfilled_req_lint = run("docs_lint.py", "--request", str(req_path))
            self.assertEqual(unfilled_req_lint.returncode, 1)
            self.assertIn("unfilled template placeholder", unfilled_req_lint.stdout)

            req_path.write_text(fill_request_placeholders(refactor_text))
            filled_req_lint = run("docs_lint.py", "--request", str(req_path))
            self.assertEqual(filled_req_lint.returncode, 0, filled_req_lint.stdout + filled_req_lint.stderr)

            # --with-flow includes Flow Comparison when user/interaction flow changes
            req_flow = run("new_doc.py", "requests", "add-auth-flow", "--docs", str(docs), "--with-flow")
            self.assertEqual(req_flow.returncode, 0, req_flow.stderr)
            flow_path = docs / "requests/002-add-auth-flow.md"
            flow_text = flow_path.read_text()
            self.assertIn("## 3. Flow Comparison", flow_text)
            self.assertIn("classDef added", flow_text)
            flow_path.write_text(fill_request_placeholders(flow_text))
            self.assertEqual(run("docs_lint.py", "--request", str(flow_path)).returncode, 0)

            # --no-flow feature omits Logic Flowchart and passes docs_lint with zero warnings
            no_flow = run(
                "new_doc.py", "features", "data-retention", "--docs", str(docs), "--no-flow", "--status", "Active"
            )
            self.assertEqual(no_flow.returncode, 0, no_flow.stderr)
            nf_path = docs / "features/003-data-retention.md"
            nf_text = nf_path.read_text()
            self.assertNotIn("Logic Flowchart", nf_text)
            nf_path.write_text(fill_feature_placeholders(nf_text))
            readme.write_text(readme.read_text() + "| 003 | [Data Retention](features/003-data-retention.md) | No | Resolved |\n")
            clean_lint = run("docs_lint.py", str(docs), "--require-features")
            self.assertEqual(clean_lint.returncode, 0, clean_lint.stdout + clean_lint.stderr)
            self.assertNotIn("WARN", clean_lint.stdout)

    def test_rejects_bad_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run("new_doc.py", "features", "Bad_Name", "--docs", str(Path(tmp) / "docs"))
            self.assertEqual(result.returncode, 1)


class GlossaryLintTests(unittest.TestCase):
    def _write_root(self, tmp, body):
        path = Path(tmp) / "docs/context.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        return path

    def test_valid_root_glossary_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_root(
                tmp,
                "# C\n\n## Language\n\n| Term | Meaning | Avoid |\n| :--- | :--- | :--- |\n"
                "| Order | A request to buy. | Purchase |\n",
            )
            self.assertEqual(run("glossary_lint.py", str(path)).returncode, 0)

    def test_empty_table_warns_but_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_root(tmp, "# C\n\n## Language\n\n| Term | Meaning | Avoid |\n| :--- | :--- | :--- |\n")
            result = run("glossary_lint.py", str(path))
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("no rows yet", result.stdout)

    def test_duplicate_term_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_root(
                tmp,
                "# C\n\n## Language\n\n| Term | Meaning | Avoid |\n| :--- | :--- | :--- |\n"
                "| Order | A. | |\n| Order | B. | |\n",
            )
            self.assertEqual(run("glossary_lint.py", str(path)).returncode, 1)

    def test_missing_meaning_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_root(
                tmp,
                "# C\n\n## Language\n\n| Term | Meaning | Avoid |\n| :--- | :--- | :--- |\n"
                "| Order | | Purchase |\n",
            )
            result = run("glossary_lint.py", str(path))
            self.assertEqual(result.returncode, 1)
            self.assertIn("no meaning", result.stdout)

    def test_strict_mode_fails_on_avoided_synonym_in_tracked_docs_but_ignores_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            path = self._write_root(
                tmp,
                "# C\n\n## Language\n\n| Term | Meaning | Avoid |\n| :--- | :--- | :--- |\n"
                "| Order | A request to buy. | Purchase |\n",
            )
            (docs / "requests").mkdir(parents=True)
            (docs / "requests/001-rename.md").write_text("Before: Purchase | After: Order\n")

            # Requests folder is ignored even under --strict
            clean_strict = run("glossary_lint.py", str(path), "--scan", str(docs), "--strict")
            self.assertEqual(clean_strict.returncode, 0, clean_strict.stdout)

            # Avoided synonym in tracked feature spec warns normally, fails with --strict
            (docs / "features").mkdir(parents=True)
            (docs / "features/001-checkout.md").write_text("Complete the purchase flow.\n")
            warn_only = run("glossary_lint.py", str(path), "--scan", str(docs))
            self.assertEqual(warn_only.returncode, 0)
            self.assertIn("WARN", warn_only.stdout)

            fail_strict = run("glossary_lint.py", str(path), "--scan", str(docs), "--strict")
            self.assertEqual(fail_strict.returncode, 1)
            self.assertIn("FAIL", fail_strict.stdout)
            self.assertIn("Purchase", fail_strict.stdout)


class AdrScanTests(unittest.TestCase):
    def test_missing_section_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = Path(tmp) / "docs/decisions"
            decisions.mkdir(parents=True)
            (decisions / "001-decisions.md").write_text(
                "# ADR-001: X\n\n## Status\nAccepted\n\n## Context\nc\n\n## Decision\nd\n"
            )
            result = run("adr_scan.py", str(decisions))
            self.assertEqual(result.returncode, 1)
            self.assertIn("Consequences", result.stdout)

    def test_unfilled_adr_template_fails_both_adr_scan_and_docs_lint(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            run("init_docs.py", "--docs", str(docs))
            run("new_doc.py", "decisions", "use-postgres", "--docs", str(docs), "--status", "Active")

            adr_res = run("adr_scan.py", str(docs / "decisions"))
            self.assertEqual(adr_res.returncode, 1)
            self.assertIn("unfilled template placeholder", adr_res.stdout)

            docs_res = run("docs_lint.py", str(docs))
            self.assertEqual(docs_res.returncode, 1)
            self.assertIn("unfilled ADR template placeholder", docs_res.stdout)

    def test_valid_and_superseded_adrs_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = Path(tmp) / "docs/decisions"
            decisions.mkdir(parents=True)
            (decisions / "001-db.md").write_text(
                "# ADR-001: SQLite\n\n## Status\nSuperseded by ADR-002\n\n## Context\nc\n\n## Decision\nd\n\n## Consequences\ne\n"
            )
            (decisions / "002-postgres.md").write_text(
                "# ADR-002: Postgres\n\n## Status\nAccepted\n\n## Context\nc\n\n## Decision\nd\n\n## Consequences\ne\n"
            )
            result = run("adr_scan.py", str(decisions))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("WARN", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
