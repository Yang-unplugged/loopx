"""Declared architecture judgment inside the existing proportionality evidence.

This checks a review's consistency and publication, never architectural truth.
It owns no Goal state, provider admission, configuration or effect authority.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
import re
from typing import Any

from .review_body import normalized_review_prose, review_section_text

PSEUDO_REFACTOR_SIGNALS_SCHEMA = "pseudo_refactor_signals_v0"

# Refactor/retirement intent markers in PR titles or branch names.
_REFACTOR_INTENT_EN_RE = re.compile(
    r"\b(?:refactor(?:ing)?|unify|unifying|retire|retiring|consolidate|consolidating|"
    r"deprecate|cleanup|clean[-_ ]?up|dedup(?:licate)?|slim|shrink|converge|convergence|"
    r"subtract(?:ion)?)\b",
    re.IGNORECASE,
)
_REFACTOR_INTENT_ZH_RE = re.compile(r"(?:减法|瘦身|收口|收敛|重构|下线|退场|去重)")
_MECHANICAL_SPLIT_STEM_RE = re.compile(
    r"(?:(?:^|[_-])mixins?$|_(?:helpers?|ops|methods|part\d+)$)",
    re.IGNORECASE,
)
_MERGE_COMMIT_RE = re.compile(
    r"^(?:Merge\s+(?:branch|remote-tracking branch|pull request)\b|Merge\s+tag\b)",
    re.IGNORECASE,
)
_PRODUCTION_CODE_SUFFIXES = (".py", ".ts", ".tsx", ".js", ".jsx")
_NON_PRODUCTION_PREFIXES = ("tests/", "docs/", "examples/", "fixtures/", ".github/")

PSEUDO_REFACTOR_ADDITIVE_MIN_NET_LINES = 150
PSEUDO_REFACTOR_ADDITIVE_RATIO = 1.5
PSEUDO_REFACTOR_MIXIN_MIN_SHRINK_LINES = 20
PSEUDO_REFACTOR_MIXIN_MIN_NET_GLUE_LINES = 20
PSEUDO_REFACTOR_MERGE_MIN_FILES = 25
PSEUDO_REFACTOR_MERGE_MIN_CHURN = 1500
PSEUDO_REFACTOR_MERGE_MIN_COMMITS = 10
PSEUDO_REFACTOR_SPRAWL_MIN_COMMITS = 15
PSEUDO_REFACTOR_SPRAWL_MIN_FILES = 30
PSEUDO_REFACTOR_SPRAWL_MIN_CHURN = 2000


ARCHITECTURE_ASSESSMENT: dict[str, Any] = {
    "decision_values": ["retain", "simplify_now", "follow_up", "not_yet_proven", "not_applicable"],
    "blocking_decisions": ["simplify_now", "not_yet_proven"],
    "fields": ["decision", "reason"],
    "applicable_fields": ["mechanisms", "current_pr_boundary", "validation_evidence"],
    "responsibility_values": ["invariant", "policy", "provider_io", "projection", "local_helper"],
    "mechanism_fields": [
        "mechanism", "responsibility", "owning_boundary", "activation_and_default",
        "failure_and_recovery", "placement_basis",
    ],
    "publication": {
        "sections": ["改动思路", "我的整体评价"],
        "fields": ["reason", "current_pr_boundary"],
    },
    "rule": (
        "Decompose the behavior-bearing mechanisms, not every file, before judging the bundle. "
        "For each, distinguish a correctness invariant, optional policy, provider IO, projection "
        "or local helper. Name the current and recommended owning boundary, activation/default "
        "scope and failure/recovery consequence. Ground placement in the target repository's "
        "accepted contract, current maintainer direction or demonstrated material risk. "
        "Do not impose LoopX architecture on another repository. Feature-off parity answers "
        "compatibility, not whether a core guarantee should be opt-in or an expensive strategy "
        "should be default. Judge those choices separately, without inventing a default change. "
        "Separate required decision/effect phases from optional observers; an optional provider "
        "cannot mint obligations or inherit unrelated hook authority. Reuse repository_reuse, "
        "authority_semantics, guidance_vs_obligation and validation_matrix as evidence. "
        "Publish the decisive reason and current_pr_boundary in 改动思路 or 我的整体评价, "
        "including the smallest repair and safe deferred owner/acceptance when staging. "
        "A stage must deliver a usable invariant through a real caller, not only an empty "
        "schema, registry or serializer; combine tightly coupled stages. Do not require all "
        "parent-roadmap work for a justified prerequisite. Unaccepted preferences or future "
        "extensions remain follow_up, not current blockers. retain requires evidenced fit; "
        "simplify_now or not_yet_proven blocks APPROVE even if the parent verdict says "
        "proportionate, CI is green and the last bug was fixed. A local change can use "
        "not_applicable with its inspected boundary, except when pseudo_refactor_signals is "
        "flagged (additive-only pseudo-refactor, mechanical Mixin/helper glue split that net-grows "
        "lines, or un-squashed branch-history pollution): flagged PRs must either block with "
        "simplify_now/REQUEST_CHANGES or publish an explicit pseudo_refactor_rebuttal in 改动思路 "
        "or 我的整体评价. The checker cannot generate insight, "
        "prove these claims, or reward a higher rejection rate."
    ),
}


def check_architecture_assessment(value: object) -> list[str]:
    """Reject inconsistent/missing declarations, leaving evidence truth to review."""
    key = "change_proportionality:architecture_assessment"
    blockers: list[str] = []
    contract = ARCHITECTURE_ASSESSMENT
    if not isinstance(value, Mapping):
        return [f"{key}:missing_assessment"]

    def require(row: Mapping[str, Any], fields: list[str], prefix: str) -> None:
        for field in fields:
            text = row.get(field)
            if not isinstance(text, str) or not text.strip():
                blockers.append(f"{prefix}:missing_or_invalid_field:{field}")

    require(value, contract["fields"], key)
    decision = value.get("decision")
    if not isinstance(decision, str) or decision not in contract["decision_values"]:
        blockers.append(f"{key}:invalid_decision")
        return blockers
    if decision in contract["blocking_decisions"]:
        blockers.append(f"{key}:blocking_decision")
    if decision == "not_applicable":
        return blockers
    require(value, [field for field in contract["applicable_fields"] if field != "mechanisms"], key)
    mechanisms = value.get("mechanisms")
    if not isinstance(mechanisms, list) or not mechanisms:
        blockers.append(f"{key}:missing_mechanisms")
        return blockers
    for index, mechanism in enumerate(mechanisms):
        prefix = f"{key}:mechanisms[{index}]"
        if not isinstance(mechanism, Mapping):
            blockers.append(f"{prefix}:not_object")
            continue
        require(mechanism, contract["mechanism_fields"], prefix)
        responsibility = mechanism.get("responsibility")
        if not isinstance(responsibility, str) or responsibility not in contract["responsibility_values"]:
            blockers.append(f"{prefix}:invalid_responsibility")
    return blockers


def architecture_publication_errors(value: object, body: str) -> list[str]:
    """The private result cannot be the only place readers see the judgment."""
    if not isinstance(value, Mapping) or value.get("decision") == "not_applicable":
        return []
    publication = ARCHITECTURE_ASSESSMENT["publication"]
    sections = [normalized_review_prose(review_section_text(body, section))
                for section in publication["sections"]]
    errors = []
    for field in publication["fields"]:
        text = value.get(field)
        normalized = normalized_review_prose(text) if isinstance(text, str) else ""
        if not normalized:
            errors.append(f"review_body:architecture_not_text:{field}")
        elif not any(normalized in section for section in sections):
            errors.append(f"review_body:architecture_not_published:{field}")
    return errors


def _claims_refactor_intent(*texts: object) -> bool:
    for raw in texts:
        text = str(raw or "").strip()
        if not text:
            continue
        if _REFACTOR_INTENT_EN_RE.search(text) or _REFACTOR_INTENT_ZH_RE.search(text):
            return True
    return False


def _is_production_code_path(path: str) -> bool:
    normalized = path.replace("\\", "/").lstrip("./")
    if not normalized or normalized.startswith(_NON_PRODUCTION_PREFIXES):
        return False
    if "/tests/" in f"/{normalized}" or "/__tests__/" in f"/{normalized}":
        return False
    return normalized.lower().endswith(_PRODUCTION_CODE_SUFFIXES)


def _int_value(value: object) -> int:
    try:
        return max(0, int(value or 0))  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return 0


def _file_status(entry: Mapping[str, Any]) -> str:
    raw = str(entry.get("changeType") or entry.get("status") or "").strip().upper()
    if raw in {"DELETED", "REMOVED"}:
        return "deleted"
    if raw == "ADDED":
        return "added"
    additions = _int_value(entry.get("additions"))
    deletions = _int_value(entry.get("deletions"))
    if additions == 0 and deletions > 0:
        return "deleted"
    if additions > 0 and deletions == 0:
        return "added"
    return "modified"


def _commit_metrics(pr: Mapping[str, Any]) -> tuple[int, int]:
    raw_commits = pr.get("commits")
    commit_count = 0
    merge_count = 0
    if isinstance(raw_commits, Sequence) and not isinstance(raw_commits, (str, bytes)):
        for commit in raw_commits:
            if not isinstance(commit, Mapping):
                continue
            commit_count += 1
            parents = commit.get("parents")
            headline = str(
                commit.get("messageHeadline")
                or commit.get("message")
                or commit.get("headline")
                or ""
            ).strip()
            if (isinstance(parents, Sequence) and not isinstance(parents, (str, bytes)) and len(parents) > 1) or (
                headline and _MERGE_COMMIT_RE.match(headline)
            ):
                merge_count += 1
        return commit_count, merge_count
    headlines = pr.get("commit_headlines")
    if isinstance(headlines, Sequence) and not isinstance(headlines, (str, bytes)):
        for raw in headlines:
            text = str(raw or "").strip()
            if not text:
                continue
            commit_count += 1
            if _MERGE_COMMIT_RE.match(text):
                merge_count += 1
    return commit_count, merge_count


def assess_pr_pseudo_refactor_signals(
    pr: Mapping[str, Any],
    files: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Detect structural pseudo-refactor and branch-pollution signals from PR metadata."""
    scale = pr.get("scale") if isinstance(pr.get("scale"), Mapping) else {}
    raw_files: Sequence[Mapping[str, Any]] = (
        files
        if files is not None
        else [
            row
            for row in (
                pr.get("files")
                if isinstance(pr.get("files"), Sequence) and not isinstance(pr.get("files"), (str, bytes))
                else pr.get("key_files")
                if isinstance(pr.get("key_files"), Sequence) and not isinstance(pr.get("key_files"), (str, bytes))
                else ()
            )
            if isinstance(row, Mapping)
        ]
    )
    total_additions = _int_value(pr.get("additions") if "additions" in pr else scale.get("additions"))
    total_deletions = _int_value(pr.get("deletions") if "deletions" in pr else scale.get("deletions"))
    changed_files = _int_value(
        pr.get("changedFiles")
        if "changedFiles" in pr
        else scale.get("changed_files")
        if "changed_files" in scale
        else len(raw_files)
    )
    if total_additions == 0 and total_deletions == 0 and raw_files:
        total_additions = sum(_int_value(row.get("additions")) for row in raw_files)
        total_deletions = sum(_int_value(row.get("deletions")) for row in raw_files)

    prod_files = [
        row for row in raw_files if _is_production_code_path(str(row.get("path") or ""))
    ]
    if prod_files:
        prod_additions = sum(_int_value(row.get("additions")) for row in prod_files)
        prod_deletions = sum(_int_value(row.get("deletions")) for row in prod_files)
        deleted_prod_files = sum(1 for row in prod_files if _file_status(row) == "deleted")
        added_prod_files = sum(1 for row in prod_files if _file_status(row) == "added")
    else:
        prod_additions = total_additions
        prod_deletions = total_deletions
        deleted_prod_files = sum(1 for row in raw_files if _file_status(row) == "deleted")
        added_prod_files = sum(1 for row in raw_files if _file_status(row) == "added")
    net_prod_lines = prod_additions - prod_deletions

    signals: list[dict[str, Any]] = []

    # 1. Additive-only pseudo-refactor: claims refactor/unify/retire yet retires 0 files and inflates lines.
    title = str(pr.get("title") or "")
    head_ref = str(pr.get("headRefName") or pr.get("head_ref") or "")
    claims_refactor = _claims_refactor_intent(title, head_ref)
    if (
        claims_refactor
        and deleted_prod_files == 0
        and net_prod_lines >= PSEUDO_REFACTOR_ADDITIVE_MIN_NET_LINES
        and prod_additions > prod_deletions * PSEUDO_REFACTOR_ADDITIVE_RATIO
    ):
        signals.append(
            {
                "id": "additive_only_pseudo_refactor",
                "severity": "blocking",
                "reason": (
                    f"PR claims refactor/unification/retirement intent but deletes 0 production files "
                    f"and net-adds +{net_prod_lines} production lines (+{prod_additions}/-{prod_deletions})."
                ),
                "evidence": {
                    "production_additions": prod_additions,
                    "production_deletions": prod_deletions,
                    "net_production_lines": net_prod_lines,
                    "deleted_production_files": deleted_prod_files,
                    "added_production_files": added_prod_files,
                },
            }
        )

    # 2. Mechanical Mixin / glue split under the 2,000-line cap that net-grows package lines.
    by_dir: dict[str, list[Mapping[str, Any]]] = {}
    for row in prod_files:
        path_text = str(row.get("path") or "").replace("\\", "/")
        parent = Path(path_text).parent.as_posix()
        by_dir.setdefault(parent, []).append(row)
    mixin_split_dirs: list[dict[str, Any]] = []
    for directory, entries in sorted(by_dir.items()):
        added_splits = [
            str(entry.get("path") or "")
            for entry in entries
            if _file_status(entry) == "added"
            and _MECHANICAL_SPLIT_STEM_RE.search(Path(str(entry.get("path") or "")).stem)
        ]
        if not added_splits:
            continue
        deleted_in_dir = [entry for entry in entries if _file_status(entry) == "deleted"]
        if deleted_in_dir:
            continue
        shrinking_siblings = [
            str(entry.get("path") or "")
            for entry in entries
            if _file_status(entry) == "modified"
            and _int_value(entry.get("deletions")) - _int_value(entry.get("additions"))
            >= PSEUDO_REFACTOR_MIXIN_MIN_SHRINK_LINES
        ]
        dir_additions = sum(_int_value(entry.get("additions")) for entry in entries)
        dir_deletions = sum(_int_value(entry.get("deletions")) for entry in entries)
        dir_net = dir_additions - dir_deletions
        if shrinking_siblings and dir_net >= PSEUDO_REFACTOR_MIXIN_MIN_NET_GLUE_LINES:
            mixin_split_dirs.append(
                {
                    "directory": directory,
                    "added_split_files": sorted(added_splits),
                    "shrinking_siblings": sorted(shrinking_siblings),
                    "dir_additions": dir_additions,
                    "dir_deletions": dir_deletions,
                    "dir_net_lines": dir_net,
                }
            )
    if mixin_split_dirs:
        signals.append(
            {
                "id": "mechanical_mixin_glue_split",
                "severity": "blocking",
                "reason": (
                    "Mechanical Mixin/helper split detected: added new split module(s) alongside "
                    "shrinking sibling(s) while net-increasing package lines."
                ),
                "evidence": {"directories": mixin_split_dirs},
            }
        )

    # 3. Un-squashed branch-history pollution giant diff.
    commit_count, merge_commit_count = _commit_metrics(pr)
    total_churn = total_additions + total_deletions
    merge_polluted = merge_commit_count >= 1 and (
        changed_files >= PSEUDO_REFACTOR_MERGE_MIN_FILES
        or total_churn >= PSEUDO_REFACTOR_MERGE_MIN_CHURN
        or commit_count >= PSEUDO_REFACTOR_MERGE_MIN_COMMITS
    )
    commit_sprawl = commit_count >= PSEUDO_REFACTOR_SPRAWL_MIN_COMMITS and (
        changed_files >= PSEUDO_REFACTOR_SPRAWL_MIN_FILES
        or total_churn >= PSEUDO_REFACTOR_SPRAWL_MIN_CHURN
    )
    if merge_polluted or commit_sprawl:
        signals.append(
            {
                "id": "branch_history_pollution_diff",
                "severity": "blocking",
                "reason": (
                    f"Un-squashed branch-history pollution: {commit_count} commit(s) "
                    f"({merge_commit_count} merge commit(s)) across {changed_files} file(s) "
                    f"with {total_churn} lines of churn; rebase/squash to the minimal exact diff."
                ),
                "evidence": {
                    "commit_count": commit_count,
                    "merge_commit_count": merge_commit_count,
                    "changed_files": changed_files,
                    "total_churn": total_churn,
                },
            }
        )

    return {
        "schema_version": PSEUDO_REFACTOR_SIGNALS_SCHEMA,
        "status": "flagged" if signals else "clear",
        "blocking_signal_count": len(signals),
        "signals": signals,
        "metrics": {
            "claims_refactor_intent": claims_refactor,
            "production_additions": prod_additions,
            "production_deletions": prod_deletions,
            "net_production_lines": net_prod_lines,
            "deleted_production_files": deleted_prod_files,
            "commit_count": commit_count,
            "merge_commit_count": merge_commit_count,
            "changed_files": changed_files,
            "total_churn": total_churn,
        },
    }


def merge_pseudo_refactor_signals(item: Mapping[str, Any]) -> dict[str, Any]:
    """Recompute live signals and retain any packet-level signals from full file/commit scan."""
    live = assess_pr_pseudo_refactor_signals(item)
    recorded = item.get("pseudo_refactor_signals")
    if not isinstance(recorded, Mapping) or recorded.get("schema_version") != PSEUDO_REFACTOR_SIGNALS_SCHEMA:
        return live
    seen: dict[str, dict[str, Any]] = {}
    for source in (recorded, live):
        raw_signals = source.get("signals")
        if isinstance(raw_signals, list):
            for entry in raw_signals:
                if isinstance(entry, Mapping) and isinstance(entry.get("id"), str):
                    seen[entry["id"]] = dict(entry)
    merged_signals = [seen[key] for key in sorted(seen)]
    return {
        "schema_version": PSEUDO_REFACTOR_SIGNALS_SCHEMA,
        "status": "flagged" if merged_signals else "clear",
        "blocking_signal_count": len(merged_signals),
        "signals": merged_signals,
        "metrics": dict(recorded.get("metrics") or live["metrics"]),
    }


def check_pseudo_refactor_gate(
    architecture_assessment: object,
    signals: Mapping[str, Any] | None,
) -> list[str]:
    """Require flagged pseudo-refactor signals to either block or carry an explicit rebuttal."""
    if not isinstance(signals, Mapping) or signals.get("status") != "flagged":
        return []
    raw_signals = signals.get("signals")
    if not isinstance(raw_signals, list) or not raw_signals:
        return []
    if not isinstance(architecture_assessment, Mapping):
        return []
    decision = architecture_assessment.get("decision")
    if decision in ARCHITECTURE_ASSESSMENT["blocking_decisions"]:
        return []
    key = "change_proportionality:architecture_assessment"
    blockers: list[str] = []
    if decision == "not_applicable":
        blockers.append(f"{key}:pseudo_refactor_not_applicable_blocked")
    rebuttal = architecture_assessment.get("pseudo_refactor_rebuttal")
    if not isinstance(rebuttal, str) or not rebuttal.strip():
        for entry in raw_signals:
            if isinstance(entry, Mapping) and isinstance(entry.get("id"), str):
                blockers.append(f"{key}:pseudo_refactor_signal_unaddressed:{entry['id']}")
    return blockers


def pseudo_refactor_publication_errors(
    architecture_assessment: object,
    signals: Mapping[str, Any] | None,
    body: str,
) -> list[str]:
    """Ensure any pseudo-refactor rebuttal used to clear a flagged PR is published visibly."""
    if not isinstance(signals, Mapping) or signals.get("status") != "flagged":
        return []
    if not isinstance(architecture_assessment, Mapping):
        return []
    decision = architecture_assessment.get("decision")
    if decision in ARCHITECTURE_ASSESSMENT["blocking_decisions"] or decision == "not_applicable":
        return []
    rebuttal = architecture_assessment.get("pseudo_refactor_rebuttal")
    if not isinstance(rebuttal, str) or not rebuttal.strip():
        return []
    normalized = normalized_review_prose(rebuttal)
    if not normalized:
        return ["review_body:architecture_not_text:pseudo_refactor_rebuttal"]
    sections = [
        normalized_review_prose(review_section_text(body, section))
        for section in ARCHITECTURE_ASSESSMENT["publication"]["sections"]
    ]
    if not any(normalized in section for section in sections):
        return ["review_body:architecture_not_published:pseudo_refactor_rebuttal"]
    return []
