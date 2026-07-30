import { describe, expect, test } from "bun:test"
import { dedupKey, normalizeCompanyTitle } from "./job-posting.ts"
import {
  normalizeKariyerCard,
  normalizeLinkedInCard,
  wrapSearchResults,
} from "./normalize.ts"

describe("dedupKey", () => {
  test("prefers URL over company+title", () => {
    expect(
      dedupKey({
        url: "https://example.com/job/1",
        company: "Acme",
        title: "Dev",
      }),
    ).toBe("https://example.com/job/1")
  })

  test("falls back to normalized company|title", () => {
    expect(dedupKey({ url: "", company: " Acme ", title: "Dev  " })).toBe("acme|dev")
  })
})

describe("normalizeCompanyTitle", () => {
  test("lowercases and collapses whitespace", () => {
    expect(normalizeCompanyTitle("Foo  Bar", "Senior   Dev")).toBe("foo bar|senior dev")
  })
})

describe("normalizeKariyerCard", () => {
  test("maps legacy card fields to JobPosting", () => {
    expect(
      normalizeKariyerCard({
        id: "123",
        title: "Yazılım Mühendisi",
        company: "Örnek A.Ş.",
        location: "İstanbul",
        date: "3 gün önce",
        url: "https://www.kariyer.net/is-ilani/x-123",
        workType: "Hibrit",
      }),
    ).toMatchObject({
      portal: "kariyer",
      id: "123",
      title: "Yazılım Mühendisi",
      company: "Örnek A.Ş.",
      location: "İstanbul",
      datePosted: "3 gün önce",
      workType: "Hibrit",
      description: null,
    })
  })
})

describe("normalizeLinkedInCard", () => {
  test("handles nullable company", () => {
    expect(
      normalizeLinkedInCard({
        id: "999",
        title: "Engineer",
        company: null,
        location: "Istanbul",
        date: "2026-01-01",
        url: "https://www.linkedin.com/jobs/view/999",
      }),
    ).toMatchObject({
      portal: "linkedin",
      company: "—",
    })
  })
})

describe("wrapSearchResults", () => {
  test("tags envelope with jobcraft schema", () => {
    const posting = normalizeKariyerCard({
      id: "1",
      title: "Dev",
      company: "Co",
      url: "https://example.com",
    })
    const env = wrapSearchResults("kariyer", 1, [posting], "no results")
    expect(env.meta.schema).toBe("jobcraft/v1")
    expect(env.meta.portal).toBe("kariyer")
    expect(env.meta.warning).toBe("no results")
    expect(env.results).toHaveLength(1)
  })
})
