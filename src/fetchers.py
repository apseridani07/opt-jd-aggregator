import datetime
import html
import re
import time
from typing import Dict, List

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.models import JobPosting


def build_session() -> requests.Session:
    session = requests.Session()
    retries = Retry(total=3, backoff_factor=1.0, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retries))
    session.headers.update({"User-Agent": "OPT-JD-Aggregator/1.0 (Personal Job Search Tool)"})
    return session


def html_to_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    soup = BeautifulSoup(unescaped, "html.parser")
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def fetch_greenhouse(session: requests.Session, company: str, slug: str) -> List[JobPosting]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    resp = session.get(url, timeout=25)
    resp.raise_for_status()
    data = resp.json()

    postings: List[JobPosting] = []
    for job in data.get("jobs", []):
        job_id = str(job.get("id", ""))
        depts = [d.get("name", "") for d in job.get("departments", []) if d.get("name")]
        postings.append(
            JobPosting(
                job_key=f"greenhouse:{slug}:{job_id}",
                ats="greenhouse",
                company=company,
                title=job.get("title", "").strip(),
                location=(job.get("location") or {}).get("name", "").strip(),
                department=", ".join(depts),
                url=job.get("absolute_url", ""),
                posted_at=job.get("updated_at", ""),
                compensation="",
                description_text=html_to_text(job.get("content", "")),
            )
        )
    return postings


def fetch_ashby(session: requests.Session, company: str, slug: str) -> List[JobPosting]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
    resp = session.get(url, timeout=25)
    resp.raise_for_status()
    data = resp.json()

    postings: List[JobPosting] = []
    for job in data.get("jobs", []):
        if job.get("isListed") is False:
            continue
        job_id = str(job.get("id", ""))
        locs = [job.get("location", "")]
        for sec in job.get("secondaryLocations", []) or []:
            if sec.get("location"):
                locs.append(sec["location"])
        location_str = "; ".join([l for l in locs if l])

        comp_obj = job.get("compensation") or {}
        comp_str = comp_obj.get("compensationTierSummary") or ""

        desc = job.get("descriptionPlain") or html_to_text(job.get("descriptionHtml", ""))

        postings.append(
            JobPosting(
                job_key=f"ashby:{slug}:{job_id}",
                ats="ashby",
                company=company,
                title=job.get("title", "").strip(),
                location=location_str,
                department=job.get("department") or job.get("team") or "",
                url=job.get("jobUrl") or job.get("applyUrl") or "",
                posted_at=job.get("publishedAt", ""),
                compensation=comp_str,
                description_text=re.sub(r"\s+", " ", desc).strip(),
            )
        )
    return postings


def fetch_lever(session: requests.Session, company: str, slug: str) -> List[JobPosting]:
    url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    resp = session.get(url, timeout=25)
    resp.raise_for_status()
    jobs = resp.json()

    postings: List[JobPosting] = []
    for job in jobs:
        job_id = str(job.get("id", ""))
        cats = job.get("categories") or {}

        parts = [job.get("descriptionPlain", "")]
        for section in job.get("lists", []) or []:
            parts.append(section.get("text", ""))
            parts.append(html_to_text(section.get("content", "")))
        parts.append(job.get("additionalPlain", ""))
        desc = re.sub(r"\s+", " ", " ".join(parts)).strip()

        created_ms = job.get("createdAt")
        posted_at = (
            datetime.datetime.fromtimestamp(created_ms / 1000, tz=datetime.timezone.utc).isoformat()
            if created_ms
            else ""
        )

        salary = job.get("salaryRange") or {}
        comp_str = ""
        if salary.get("min") and salary.get("max"):
            comp_str = f"{salary.get('currency', 'USD')} {salary['min']:,} - {salary['max']:,}"

        postings.append(
            JobPosting(
                job_key=f"lever:{slug}:{job_id}",
                ats="lever",
                company=company,
                title=job.get("text", "").strip(),
                location=cats.get("location", "").strip(),
                department=cats.get("department") or cats.get("team") or "",
                url=job.get("hostedUrl") or job.get("applyUrl") or "",
                posted_at=posted_at,
                compensation=comp_str,
                description_text=desc,
            )
        )
    return postings


FETCHER_MAP = {
    "greenhouse": fetch_greenhouse,
    "ashby": fetch_ashby,
    "lever": fetch_lever,
}


def fetch_all_companies(companies: List[Dict[str, str]], delay_sec: float = 0.5) -> List[JobPosting]:
    session = build_session()
    all_jobs: List[JobPosting] = []

    for entry in companies:
        name = entry["name"]
        ats = entry["ats"].lower()
        slug = entry["slug"]
        fetcher = FETCHER_MAP.get(ats)
        if not fetcher:
            print(f"[WARN] Unsupported ATS '{ats}' for {name}")
            continue
        try:
            jobs = fetcher(session, name, slug)
            print(f"[OK]   {name:<15} ({ats:<10}) -> {len(jobs):>4} total open jobs")
            all_jobs.extend(jobs)
        except requests.HTTPError as e:
            print(f"[SKIP] {name:<15} ({ats}:{slug}) -> HTTP {e.response.status_code}")
        except Exception as e:
            print(f"[ERR]  {name:<15} ({ats}:{slug}) -> {e}")
        time.sleep(delay_sec)

    return all_jobs