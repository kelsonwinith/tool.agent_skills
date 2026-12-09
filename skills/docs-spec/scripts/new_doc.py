#!/usr/bin/env python3
"""Create a new document with the next free number in a docs subfolder.

Allocates the next zero-padded NNN in docs/<subfolder>/ and writes a file with
the standard template (including Mermaid flowchart and cross-feature conflict check
for features).

Usage:
    python scripts/new_doc.py <subfolder> <kebab-name> [--docs docs] [--title TITLE] [--status Draft]

Example:
    python scripts/new_doc.py features user-authentication --title "User Authentication"
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

SUBFOLDER_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NUMBERED_RE = re.compile(r"^(\d{3})-")
VALID_STATUS = ("Draft", "Active")

FEATURE_FLOW_SECTION = """
## 2. Logic Flowchart
```mermaid
flowchart TD
    Start([User Trigger]) --> Check{{Input Valid?}}
    Check -->|Yes| Execute[Process Action]
    Check -->|No| Fail[Return Error]
    Execute --> Done([Complete])
```
"""

FEATURE_TEMPLATE = """# {number}: {title}

**Document Version**: 0.1.0  
**Status**: {status}  
**Last Modified**: {date}

## 1. Purpose & Scope
- **Summary**: [1-2 sentence summary of what this feature achieves]
- **Out of Scope**: [Explicit non-goals and excluded behaviors]
{flow_section}
## {req_num}. Requirements, Edge Cases & Permissions
- **FR-001**: [Primary functional requirement]
- **FR-002**: [Secondary requirement or state transition constraint]
- **EC-001**: [Edge case, error/empty state, or auth/permission boundary]

## {conflict_num}. Cross-Feature Conflict & Overlap Check
- **Dependencies**: [Referenced `context.md` terms/invariants (`INV-*`) and data models]
- **Potential Overlaps**: [List related features under docs/features/ or `None`]
- **Collision Resolution**: [Verify no contradictory business rules or state conflicts, or document cascade resolution]
"""

DECISION_TEMPLATE = """# ADR-{number}: {title}

## Status
{status}

## Context
[What problem are we solving? What are the constraints, requirements, and background?]

## Decision
[What is the change/choice being made? What technology, pattern, or architecture is selected?]

## Alternatives Considered
- **Option 1**: [Description and why it was rejected]
- **Option 2**: [Description and why it was rejected]

## Consequences
- **Positive**: [Benefits, simplifications, performance improvements]
- **Negative / Trade-offs**: [Complexity, migration cost, limitations]
"""

REQUEST_FLOW_SECTION = """
## 3. Flow Comparison

### Current Flow
```mermaid
flowchart TD
    Start([Trigger]) --> Existing[Current Behavior]
```

### Proposed Flow
```mermaid
flowchart TD
    classDef added fill:#064e3b,stroke:#34d399,stroke-width:3px,color:#ffffff;
    classDef changed fill:#78350f,stroke:#fbbf24,stroke-width:3px,color:#ffffff;

    Start([Trigger]) --> Updated[Updated Behavior]:::changed
    Updated --> NewStep[New Validation / Action]:::added
```
"""

REQUEST_TEMPLATE = """# Request {number}: {title}

**Date**: {date}  
**Intent**: [Refactor / Rename | Update Existing Feature | New Feature | Remove Feature]

## 1. Overview & Scope
- **Summary**: [1-2 sentence plain summary of the requested change]
- **Out of Scope**: [Explicit exclusions agreed during alignment, or `N/A (code-only refactor)`]

## 2. Comparison Table
| Area / Context | Before (Current) | After (Proposed) | Document Reference |
| :--- | :--- | :--- | :--- |
| [Feature / Rule / Term / Model] | [Existing state or None] | [Proposed state] | [e.g. `docs/features/...`, `docs/context.md`, or `None (code-only refactor)`] |
{flow_section}
## {conflict_num}. Resolved Gaps, Edge Cases & Conflict Audit
- **Resolved Decisions & Edge Cases**: [Key grilling answers, error/empty/auth handling, or `N/A (unambiguous internal refactor)`]
- **Audited Docs & Code**: [List checked `docs/features/*.md`, `docs/context.md` (`INV-*`), `docs/architecture.md`, `docs/decisions/*.md`, and code modules]
- **Conflict Resolution**: [No conflicts | Cascading updates listed in Comparison Table above]
"""

GENERIC_TEMPLATE = """# {title}

**Document Version**: 0.1.0  
**Status**: {status}  
**Last Modified**: {date}

## Overview
[Description of {title}]
"""


def next_number(subfolder_dir: Path) -> int:
    highest = 0
    if subfolder_dir.is_dir():
        for path in subfolder_dir.glob("*.md"):
            match = NUMBERED_RE.match(path.name)
            if match:
                highest = max(highest, int(match.group(1)))
    return highest + 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("subfolder", help="registered docs subfolder (e.g. features, decisions)")
    parser.add_argument("name", help="kebab-case document name, without the number or .md")
    parser.add_argument("--docs", default="docs", help="path to the docs directory (default: docs)")
    parser.add_argument("--title", default=None, help="document title (default: derived from the name)")
    parser.add_argument("--status", default="Draft", choices=VALID_STATUS, help="initial status (default: Draft)")
    parser.add_argument(
        "--with-flow",
        action="store_true",
        help="for requests: include Flow Comparison section (use only when user/interaction flow changes)",
    )
    parser.add_argument(
        "--no-flow",
        action="store_true",
        help="for features: omit Logic Flowchart section when the feature has no user/interaction flow",
    )
    args = parser.parse_args()

    if not SUBFOLDER_RE.match(args.subfolder):
        print(f"FAIL  subfolder '{args.subfolder}' must be lowercase kebab-case", file=sys.stderr)
        return 1

    name = re.sub(r"^\d{3}-", "", args.name)
    if not NAME_RE.match(name):
        print(f"FAIL  name '{args.name}' must be lowercase kebab-case (no number, no .md)", file=sys.stderr)
        return 1

    docs = Path(args.docs)
    subfolder_dir = docs / args.subfolder
    number_val = next_number(subfolder_dir)
    number_str = f"{number_val:03d}"
    filename = f"{number_str}-{name}.md"
    path = subfolder_dir / filename

    if path.exists():
        print(f"FAIL  {path} already exists", file=sys.stderr)
        return 1

    title = args.title or " ".join(word.capitalize() for word in name.split("-"))
    today = datetime.date.today().isoformat()

    if args.subfolder == "features":
        include_flow = not args.no_flow
        content = FEATURE_TEMPLATE.format(
            number=number_str,
            title=title,
            status=args.status,
            date=today,
            flow_section=FEATURE_FLOW_SECTION if include_flow else "",
            req_num=3 if include_flow else 2,
            conflict_num=4 if include_flow else 3,
        )
    elif args.subfolder == "decisions":
        content = DECISION_TEMPLATE.format(
            number=number_str,
            title=title,
            status="Proposed" if args.status == "Draft" else "Accepted",
        )
    elif args.subfolder == "requests":
        content = REQUEST_TEMPLATE.format(
            number=number_str,
            title=title,
            date=today,
            flow_section=REQUEST_FLOW_SECTION if args.with_flow else "",
            conflict_num=4 if args.with_flow else 3,
        )
    else:
        content = GENERIC_TEMPLATE.format(
            title=title,
            status=args.status,
            date=today,
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

    print(f"CREATE  {path}")
    print(f"\nNext: fill in the document details, flowchart, and verify conflict check against existing features.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
