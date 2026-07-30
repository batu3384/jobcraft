/** Canonical Jobcraft job posting types — shared by portal CLIs and state layer. */

export const PORTALS = ["kariyer", "yenibiris", "eleman", "linkedin", "web"] as const
export type PortalId = (typeof PORTALS)[number]

export const FIT_LEVELS = ["high", "medium", "low"] as const
export type FitLevel = (typeof FIT_LEVELS)[number]

export const SEEN_STATUSES = ["new", "skipped", "evaluated", "ranked", "expired"] as const
export type SeenJobStatus = (typeof SEEN_STATUSES)[number]

export const JOBCRAFT_SCHEMA = "jobcraft/v1" as const

/** Normalized posting from any portal CLI (JSON `results[]` item). */
export interface JobPosting {
  id: string
  portal: PortalId
  title: string
  company: string
  location: string | null
  url: string
  datePosted: string | null
  workType: string | null
  description: string | null
}

/** Persisted entry in job_scraper/seen_jobs.json (snake_case on disk). */
export interface SeenJobRecord {
  portal: PortalId
  id: string
  title: string
  company: string
  location: string | null
  url: string
  date_posted: string | null
  work_type: string | null
  description: string | null
  first_seen: string
  fit: FitLevel
  status: SeenJobStatus
  rank_score?: number
  rank_verdict?: string
  rank_date?: string
}

export interface PortalSearchEnvelope {
  meta: {
    count: number
    page: number
    portal: PortalId
    schema: typeof JOBCRAFT_SCHEMA
    warning?: string
  }
  results: JobPosting[]
}

export function normalizeWhitespace(value: string): string {
  return value.trim().replace(/\s+/g, " ")
}

export function normalizeCompanyTitle(company: string, title: string): string {
  const c = normalizeWhitespace(company).toLowerCase()
  const t = normalizeWhitespace(title).toLowerCase()
  return `${c}|${t}`
}

/** Dedup key: prefer canonical URL, else company+title. */
export function dedupKey(job: Pick<JobPosting, "url" | "company" | "title">): string {
  const url = job.url?.trim()
  if (url) return url
  return normalizeCompanyTitle(job.company || "", job.title || "")
}

export function postingToSeenRecord(
  posting: JobPosting,
  opts: { firstSeen: string; fit: FitLevel; status?: SeenJobStatus },
): SeenJobRecord {
  return {
    portal: posting.portal,
    id: posting.id,
    title: posting.title,
    company: posting.company,
    location: posting.location,
    url: posting.url,
    date_posted: posting.datePosted,
    work_type: posting.workType,
    description: posting.description,
    first_seen: opts.firstSeen,
    fit: opts.fit,
    status: opts.status ?? "new",
  }
}

export function seenRecordToPosting(record: SeenJobRecord): JobPosting {
  return {
    id: record.id,
    portal: record.portal,
    title: record.title,
    company: record.company,
    location: record.location,
    url: record.url,
    datePosted: record.date_posted,
    workType: record.work_type,
    description: record.description,
  }
}
