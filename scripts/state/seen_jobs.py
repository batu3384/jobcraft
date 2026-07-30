"""seen_jobs.json — load, validate, merge, rank updates."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from .atomic import atomic_write_text
from .keys import dedup_key, normalize_company_title

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = REPO_ROOT / "job_scraper" / "seen_jobs.json"

PORTALS = {"kariyer", "yenibiris", "eleman", "linkedin", "web"}
FIT_LEVELS = {"high", "medium", "low"}
STATUSES = {"new", "skipped", "evaluated", "ranked", "expired"}


def today_iso() -> str:
    return date.today().isoformat()


def empty_state() -> dict[str, Any]:
    return {"seen": {}}


def load(path: Path = DEFAULT_PATH) -> dict[str, Any]:
    if not path.exists():
        return empty_state()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "seen" not in data or not isinstance(data["seen"], dict):
        raise ValueError(f"invalid seen_jobs structure: {path}")
    return data


def save(path: Path, data: dict[str, Any]) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def validate_entry(key: str, entry: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = ("title", "company", "url", "first_seen", "fit", "status", "portal")
    for field in required:
        if field not in entry:
            errors.append(f"{key}: missing {field}")
    if entry.get("portal") not in PORTALS:
        errors.append(f"{key}: invalid portal")
    if entry.get("fit") not in FIT_LEVELS:
        errors.append(f"{key}: invalid fit")
    if entry.get("status") not in STATUSES:
        errors.append(f"{key}: invalid status")
    return errors


def posting_from_entry(entry: dict[str, Any]) -> dict[str, str]:
    return {
        "url": str(entry.get("url", "")),
        "company": str(entry.get("company", "")),
        "title": str(entry.get("title", "")),
    }


def is_tracked_applied(tracker_rows: list[dict[str, str]], company: str, title: str) -> bool:
    needle = normalize_company_title(company, title)
    for row in tracker_rows:
        row_key = normalize_company_title(row.get("company", ""), row.get("role", ""))
        if row_key == needle:
            return True
    return False


def merge_posting(
    state: dict[str, Any],
    posting: dict[str, Any],
    *,
    fit: str = "medium",
    status: str = "new",
    first_seen: str | None = None,
) -> tuple[str, bool]:
    """Merge a JobPosting (camelCase) into state. Returns (key, created)."""
    portal = posting.get("portal", "web")
    if portal not in PORTALS:
        raise ValueError(f"invalid portal: {portal}")

    key = dedup_key(
        url=str(posting.get("url", "")),
        company=str(posting.get("company", "")),
        title=str(posting.get("title", "")),
    )
    seen = state.setdefault("seen", {})
    if key in seen:
        return key, False

    entry = {
        "portal": portal,
        "id": str(posting.get("id", "")),
        "title": str(posting.get("title", "")),
        "company": str(posting.get("company", "")),
        "location": posting.get("location"),
        "url": str(posting.get("url", key)),
        "date_posted": posting.get("datePosted"),
        "work_type": posting.get("workType"),
        "description": posting.get("description"),
        "first_seen": first_seen or today_iso(),
        "fit": fit if fit in FIT_LEVELS else "medium",
        "status": status if status in STATUSES else "new",
    }
    errs = validate_entry(key, entry)
    if errs:
        raise ValueError("; ".join(errs))
    seen[key] = entry
    return key, True


def apply_rank_update(
    state: dict[str, Any],
    key: str,
    *,
    status: str,
    rank_score: float | None = None,
    rank_verdict: str | None = None,
    rank_date: str | None = None,
) -> None:
    seen = state.setdefault("seen", {})
    if key not in seen:
        raise KeyError(f"unknown key: {key}")
    entry = seen[key]
    if status not in STATUSES:
        raise ValueError(f"invalid status: {status}")
    entry["status"] = status
    if rank_score is not None:
        entry["rank_score"] = rank_score
    if rank_verdict is not None:
        entry["rank_verdict"] = rank_verdict
    if rank_date is not None:
        entry["rank_date"] = rank_date
    elif status == "ranked":
        entry["rank_date"] = today_iso()


def cmd_list(args: argparse.Namespace) -> int:
    state = load(Path(args.path))
    rows = []
    for key, entry in state.get("seen", {}).items():
        if args.status and entry.get("status") != args.status:
            continue
        rows.append({"key": key, **entry})
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print(f"{row['key']}\t{row.get('status')}\t{row.get('company')}\t{row.get('title')}")
    return 0


def cmd_merge_stdin(args: argparse.Namespace) -> int:
    payload = json.load(sys.stdin)
    path = Path(args.path)
    state = load(path)

    postings: list[dict[str, Any]]
    if isinstance(payload, dict) and "results" in payload:
        postings = payload["results"]
    elif isinstance(payload, list):
        postings = payload
    elif isinstance(payload, dict) and "portal" in payload:
        postings = [payload]
    else:
        print("stdin must be portal envelope, JobPosting[], or single JobPosting", file=sys.stderr)
        return 1

    created = 0
    skipped = 0
    for posting in postings:
        if not isinstance(posting, dict):
            continue
        _, is_new = merge_posting(
            state,
            posting,
            fit=args.fit,
            status=args.status,
            first_seen=args.first_seen,
        )
        if is_new:
            created += 1
        else:
            skipped += 1

    save(path, state)
    result = {"created": created, "skipped": skipped, "total": len(state.get("seen", {}))}
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_rank_batch(args: argparse.Namespace) -> int:
    path = Path(args.path)
    state = load(path)
    updates = json.loads(args.updates)
    if not isinstance(updates, list):
        print("updates must be a JSON array", file=sys.stderr)
        return 1
    for item in updates:
        apply_rank_update(
            state,
            item["key"],
            status=item["status"],
            rank_score=item.get("rank_score"),
            rank_verdict=item.get("rank_verdict"),
            rank_date=item.get("rank_date"),
        )
    save(path, state)
    print(json.dumps({"updated": len(updates)}, ensure_ascii=False))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    state = load(Path(args.path))
    errors: list[str] = []
    for key, entry in state.get("seen", {}).items():
        if not isinstance(entry, dict):
            errors.append(f"{key}: not an object")
            continue
        errors.extend(validate_entry(key, entry))
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "count": len(state.get("seen", {}))}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Jobcraft seen_jobs.json state CLI")
    p.add_argument("--path", default=str(DEFAULT_PATH), help="Path to seen_jobs.json")
    sub = p.add_subparsers(dest="cmd", required=True)

    ls = sub.add_parser("list", help="List entries")
    ls.add_argument("--status", choices=sorted(STATUSES))
    ls.add_argument("--json", action="store_true")
    ls.set_defaults(func=cmd_list)

    mg = sub.add_parser("merge", help="Merge JobPosting JSON from stdin")
    mg.add_argument("--fit", default="medium", choices=sorted(FIT_LEVELS))
    mg.add_argument("--status", default="new", choices=sorted(STATUSES))
    mg.add_argument("--first-seen", dest="first_seen")
    mg.set_defaults(func=cmd_merge_stdin)

    rk = sub.add_parser("rank-batch", help="Apply rank updates from JSON array")
    rk.add_argument("updates", help='JSON array: [{"key":"...","status":"ranked","rank_score":78,...}]')
    rk.set_defaults(func=cmd_rank_batch)

    val = sub.add_parser("validate", help="Validate file against schema rules")
    val.set_defaults(func=cmd_validate)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
