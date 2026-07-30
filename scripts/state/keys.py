"""Dedup keys shared with .agents/skills/_lib/job-posting.ts."""

from __future__ import annotations

import re


def normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def normalize_company_title(company: str, title: str) -> str:
    c = normalize_whitespace(company).lower()
    t = normalize_whitespace(title).lower()
    return f"{c}|{t}"


def normalize_company(company: str) -> str:
    return normalize_whitespace(company).lower()


def normalize_role(role: str) -> str:
    return normalize_whitespace(role).lower()


def dedup_key(*, url: str, company: str, title: str) -> str:
    u = url.strip()
    if u:
        return u
    return normalize_company_title(company, title)
