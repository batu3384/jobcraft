import {
  type JobPosting,
  type PortalId,
  type PortalSearchEnvelope,
  JOBCRAFT_SCHEMA,
} from "./job-posting.ts"

type LooseCard = Record<string, unknown>

function str(value: unknown): string {
  return typeof value === "string" ? value.trim() : ""
}

function nullableStr(value: unknown): string | null {
  const s = str(value)
  return s ? s : null
}

function basePosting(
  portal: PortalId,
  card: LooseCard,
  overrides: Partial<JobPosting> = {},
): JobPosting {
  const id = str(card.id) || str(overrides.id)
  const title = str(card.title) || str(overrides.title)
  const company = str(card.company) || str(overrides.company) || "—"
  const url = str(card.url) || str(overrides.url)
  return {
    id,
    portal,
    title,
    company,
    location: nullableStr(card.location ?? overrides.location),
    url,
    datePosted:
      nullableStr(card.datePosted) ??
      nullableStr(card.date) ??
      nullableStr(overrides.datePosted),
    workType:
      nullableStr(card.workType) ??
      nullableStr(card.employmentType) ??
      nullableStr(overrides.workType),
    description: nullableStr(card.description ?? overrides.description),
  }
}

export function normalizeKariyerCard(card: LooseCard): JobPosting {
  return basePosting("kariyer", card)
}

export function normalizeKariyerDetail(detail: LooseCard): JobPosting {
  return basePosting("kariyer", detail, {
    description: nullableStr(detail.description),
  })
}

export function normalizeYenibirisCard(card: LooseCard): JobPosting {
  return basePosting("yenibiris", card)
}

export function normalizeYenibirisDetail(detail: LooseCard): JobPosting {
  return basePosting("yenibiris", detail, {
    datePosted: nullableStr(detail.datePosted),
    workType: nullableStr(detail.employmentType),
    description: nullableStr(detail.description),
  })
}

export function normalizeElemanCard(card: LooseCard): JobPosting {
  return basePosting("eleman", card)
}

export function normalizeElemanDetail(detail: LooseCard): JobPosting {
  return basePosting("eleman", detail, {
    datePosted: nullableStr(detail.datePosted),
    workType: nullableStr(detail.employmentType),
    description: nullableStr(detail.description),
  })
}

export function normalizeLinkedInCard(card: LooseCard): JobPosting {
  return basePosting("linkedin", card, {
    company: str(card.company) || "—",
  })
}

export function normalizeLinkedInDetail(detail: LooseCard): JobPosting {
  return basePosting("linkedin", detail, {
    company: str(detail.company) || "—",
    workType: nullableStr(detail.employmentType),
    description: nullableStr(detail.description),
  })
}

export function wrapSearchResults(
  portal: PortalId,
  page: number,
  results: JobPosting[],
  warning?: string,
): PortalSearchEnvelope {
  const meta: PortalSearchEnvelope["meta"] = {
    count: results.length,
    page,
    portal,
    schema: JOBCRAFT_SCHEMA,
  }
  if (warning) meta.warning = warning
  return { meta, results }
}
