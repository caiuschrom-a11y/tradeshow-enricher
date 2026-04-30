"""Enrich a single (name, company, [optional title]) attendee row.

Pipeline:
  1. Fetch the company's homepage
  2. Fetch the attendee's LinkedIn (skip — premium API; v1)
  3. Qwen extracts: company size, industry, recent news, role fit-score

For LinkedIn lookup the operator typically uses Apollo / Clay /
RocketReach as the data source. This module handles the homepage +
classification path.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import httpx
from openai import OpenAI
from selectolax.parser import HTMLParser
from tenacity import retry, stop_after_attempt, wait_exponential

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "qwen3-30b"
USER_AGENT = "tradeshow-enricher/0.1 (research)"


@dataclass
class Enrichment:
    company: str
    company_size: str | None       # 1-10|11-50|51-200|201-1000|1000+
    industry: str | None
    recent_news: str | None
    fit_score: float
    fit_reasoning: str


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def fetch_homepage_text(url: str, *, max_chars: int = 6000) -> str:
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=15.0, follow_redirects=True) as c:
        try:
            r = c.get(url)
            r.raise_for_status()
        except httpx.HTTPError:
            return ""
    tree = HTMLParser(r.text)
    for tag in ("script", "style"):
        for n in tree.css(tag):
            n.decompose()
    body = tree.css_first("body")
    return body.text(separator=" ", strip=True)[:max_chars] if body else ""


PROMPT = """You enrich a tradeshow attendee row from their company's homepage.

Output STRICT JSON:
{
  "company_size": "1-10|11-50|51-200|201-1000|1000+|unknown",
  "industry": "string or null",
  "recent_news": "<= 25 words on most relevant recent dev or null",
  "fit_score": 0.0-1.0,
  "fit_reasoning": "<= 30 words"
}

Score against the ICP provided. Score 1.0 = textbook fit; 0.0 = clear mismatch.
"""


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def enrich_attendee(*, full_name: str, company: str, company_url: str,
                     icp: str, title: str | None = None,
                     client: OpenAI | None = None) -> Enrichment:
    homepage_text = fetch_homepage_text(company_url)

    c = client or OpenAI(base_url=DEFAULT_BASE_URL, api_key="lm-studio")
    user = f"""Attendee: {full_name}
Title: {title or '(unknown)'}
Company: {company}
URL: {company_url}

Homepage excerpt:
{homepage_text[:3500]}

ICP we're looking for:
{icp}"""

    resp = c.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": user},
        ],
        max_tokens=400, temperature=0.0,
        response_format={"type": "json_object"},
    )
    text = (resp.choices[0].message.content or "").strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    data = json.loads(text)
    return Enrichment(
        company=company,
        company_size=data.get("company_size"),
        industry=data.get("industry"),
        recent_news=data.get("recent_news"),
        fit_score=float(data.get("fit_score", 0.0)),
        fit_reasoning=str(data.get("fit_reasoning", ""))[:200],
    )
