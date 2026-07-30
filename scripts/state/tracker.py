"""job_search_tracker.csv — validated read/write."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from .atomic import atomic_write_text
from .keys import normalize_company, normalize_company_title, normalize_role

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = REPO_ROOT / "job_search_tracker.csv"

HEADER = [
    "date",
    "company",
    "sector",
    "role",
    "role_type",
    "channel",
    "status",
    "contact_person",
    "fit_rating",
    "notes",
    "cv_file",
    "cover_letter_file",
    "source",
]

OUTCOME_STATUSES = {
    "in_progress",
    "applied",
    "interview",
    "interview_only",
    "offer",
    "hired",
    "offer_declined",
    "rejected",
    "no_response",
}


def today_iso() -> str:
    return date.today().isoformat()


def load_rows(path: Path = DEFAULT_PATH) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != HEADER:
            raise ValueError(f"invalid tracker header in {path}")
        return [{k: (row.get(k) or "").strip() for k in HEADER} for row in reader]


def save_rows(path: Path, rows: list[dict[str, str]]) -> None:
    lines: list[str] = []
    buf = []
    import io

    sio = io.StringIO()
    writer = csv.DictWriter(sio, fieldnames=HEADER, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in HEADER})
    atomic_write_text(path, sio.getvalue())


def find_rows(rows: list[dict[str, str]], company: str, role: str | None = None) -> list[dict[str, str]]:
    company_n = normalize_company(company)
    role_n = normalize_role(role) if role is not None else None
    matches = []
    for row in rows:
        if normalize_company(row.get("company", "")) != company_n:
            continue
        if role_n is not None and normalize_role(row.get("role", "")) != role_n:
            continue
        matches.append(row)
    return matches


def is_applied(rows: list[dict[str, str]], company: str, role: str) -> bool:
    return len(find_rows(rows, company, role)) > 0


def add_row(
    rows: list[dict[str, str]],
    *,
    company: str,
    role: str,
    status: str = "in_progress",
    channel: str = "",
    source: str = "",
    notes: str = "",
    sector: str = "",
    role_type: str = "",
    contact_person: str = "",
    fit_rating: str = "",
    cv_file: str = "",
    cover_letter_file: str = "",
    row_date: str | None = None,
) -> dict[str, str]:
    if status not in OUTCOME_STATUSES:
        raise ValueError(f"invalid status: {status}")
    row = {k: "" for k in HEADER}
    row.update(
        {
            "date": row_date or today_iso(),
            "company": company.strip(),
            "role": role.strip(),
            "status": status,
            "channel": channel,
            "source": source,
            "notes": notes,
            "sector": sector,
            "role_type": role_type,
            "contact_person": contact_person,
            "fit_rating": fit_rating,
            "cv_file": cv_file,
            "cover_letter_file": cover_letter_file,
        }
    )
    rows.append(row)
    return row


def update_status(
    rows: list[dict[str, str]],
    company: str,
    role: str,
    *,
    status: str,
    notes: str | None = None,
) -> int:
    if status not in OUTCOME_STATUSES:
        raise ValueError(f"invalid status: {status}")
    matches = find_rows(rows, company, role)
    if not matches:
        return 0
    for row in matches:
        row["status"] = status
        if notes is not None:
            row["notes"] = notes
    return len(matches)


def exclusion_keys(rows: list[dict[str, str]]) -> set[str]:
    keys: set[str] = set()
    for row in rows:
        keys.add(normalize_company_title(row.get("company", ""), row.get("role", "")))
    return keys

def cmd_list(args: argparse.Namespace) -> int:
    rows = load_rows(Path(args.path))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print(f"{row['date']}\t{row['company']}\t{row['role']}\t{row['status']}")
    return 0


def cmd_is_applied(args: argparse.Namespace) -> int:
    rows = load_rows(Path(args.path))
    applied = is_applied(rows, args.company, args.role)
    print(json.dumps({"applied": applied}))
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    path = Path(args.path)
    rows = load_rows(path) if path.exists() else []
    if is_applied(rows, args.company, args.role) and not args.force:
        print(json.dumps({"created": False, "reason": "already_tracked"}))
        return 0
    add_row(
        rows,
        company=args.company,
        role=args.role,
        status=args.status,
        channel=args.channel or "",
        source=args.source or "",
        notes=args.notes or "",
        sector=args.sector or "",
        role_type=args.role_type or "",
        contact_person=args.contact_person or "",
        fit_rating=args.fit_rating or "",
        cv_file=args.cv_file or "",
        cover_letter_file=args.cover_letter_file or "",
    )
    save_rows(path, rows)
    print(json.dumps({"created": True, "total": len(rows)}))
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    path = Path(args.path)
    rows = load_rows(path)
    count = update_status(rows, args.company, args.role, status=args.status, notes=args.notes)
    if count == 0:
        print(json.dumps({"updated": 0, "error": "not_found"}), file=sys.stderr)
        return 1
    save_rows(path, rows)
    print(json.dumps({"updated": count}))
    return 0


def cmd_exclusions(args: argparse.Namespace) -> int:
    rows = load_rows(Path(args.path))
    keys = sorted(exclusion_keys(rows))
    print(json.dumps(keys, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Jobcraft job_search_tracker.csv state CLI")
    p.add_argument("--path", default=str(DEFAULT_PATH))
    sub = p.add_subparsers(dest="cmd", required=True)

    ls = sub.add_parser("list")
    ls.add_argument("--json", action="store_true")
    ls.set_defaults(func=cmd_list)

    chk = sub.add_parser("is-applied")
    chk.add_argument("--company", required=True)
    chk.add_argument("--role", required=True)
    chk.set_defaults(func=cmd_is_applied)

    add = sub.add_parser("add")
    add.add_argument("--company", required=True)
    add.add_argument("--role", required=True)
    add.add_argument("--status", default="in_progress", choices=sorted(OUTCOME_STATUSES))
    add.add_argument("--channel", default="")
    add.add_argument("--source", default="")
    add.add_argument("--notes", default="")
    add.add_argument("--sector", default="")
    add.add_argument("--role-type", dest="role_type", default="")
    add.add_argument("--contact-person", dest="contact_person", default="")
    add.add_argument("--fit-rating", dest="fit_rating", default="")
    add.add_argument("--cv-file", dest="cv_file", default="")
    add.add_argument("--cover-letter-file", dest="cover_letter_file", default="")
    add.add_argument("--force", action="store_true")
    add.set_defaults(func=cmd_add)

    upd = sub.add_parser("update")
    upd.add_argument("--company", required=True)
    upd.add_argument("--role", required=True)
    upd.add_argument("--status", required=True, choices=sorted(OUTCOME_STATUSES))
    upd.add_argument("--notes", default=None)
    upd.set_defaults(func=cmd_update)

    ex = sub.add_parser("exclusions")
    ex.set_defaults(func=cmd_exclusions)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
