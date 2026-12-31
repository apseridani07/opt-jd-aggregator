import csv
import datetime
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import List

from src.models import JobPosting


def sync_sqlite(jobs: List[JobPosting], db_path: Path) -> List[JobPosting]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            job_key TEXT PRIMARY KEY,
            company TEXT,
            role_track TEXT,
            title TEXT,
            location TEXT,
            seniority TEXT,
            sponsorship_status TEXT,
            url TEXT,
            first_seen_at TEXT,
            last_seen_at TEXT
        )
        """
    )

    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    for job in jobs:
        cur.execute("SELECT first_seen_at FROM jobs WHERE job_key = ?", (job.job_key,))
        row = cur.fetchone()
        if row:
            job.is_new = False
            cur.execute("UPDATE jobs SET last_seen_at = ? WHERE job_key = ?", (now, job.job_key))
        else:
            job.is_new = True
            cur.execute(
                """
                INSERT INTO jobs (
                    job_key, company, role_track, title, location,
                    seniority, sponsorship_status, url, first_seen_at, last_seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.job_key, job.company, job.role_track, job.title, job.location,
                    job.seniority, job.sponsorship_status, job.url, now, now,
                ),
            )

    conn.commit()
    conn.close()
    return jobs


def export_csv(jobs: List[JobPosting], csv_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    # Prioritize: New first -> Sponsor-friendly first -> Company
    status_rank = {"EXPLICIT_SPONSOR": 0, "LIKELY_OK": 1, "NO_SPONSORSHIP_FLAG": 2}
    sorted_jobs = sorted(
        jobs,
        key=lambda j: (not j.is_new, status_rank.get(j.sponsorship_status, 9), j.role_track, j.company),
    )

    fieldnames = [
        "is_new", "sponsorship_status", "role_track", "seniority", "company",
        "title", "location", "compensation", "matched_skills", "sponsorship_notes",
        "posted_at", "url",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for j in sorted_jobs:
            writer.writerow({
                "is_new": "NEW" if j.is_new else "SEEN",
                "sponsorship_status": j.sponsorship_status,
                "role_track": j.role_track,
                "seniority": j.seniority,
                "company": j.company,
                "title": j.title,
                "location": j.location,
                "compensation": j.compensation,
                "matched_skills": ", ".join(j.matched_skills),
                "sponsorship_notes": j.sponsorship_notes,
                "posted_at": j.posted_at,
                "url": j.url,
            })


def export_skill_report(jobs: List[JobPosting], report_path: Path) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    eligible = [j for j in jobs if j.sponsorship_status != "NO_SPONSORSHIP_FLAG"]

    by_track = defaultdict(list)
    for j in eligible:
        by_track[j.role_track].append(j)

    lines = [
        "# Live JD Skill Frequency & OPT Job Market Report",
        f"_Generated on {datetime.date.today().isoformat()}_",
        "",
        f"- **Total Matching US Roles:** {len(jobs)}",
        f"- **OPT / Sponsor-Friendly Roles:** {len(eligible)}",
        f"- **Flagged No-Sponsorship / Clearance:** {len(jobs) - len(eligible)}",
        f"- **New Since Last Run:** {sum(1 for j in eligible if j.is_new)}",
        "",
        "---",
        "",
    ]

    for track in sorted(by_track.keys()):
        track_jobs = by_track[track]
        counts = Counter(skill for j in track_jobs for skill in j.matched_skills)
        lines.append(f"## {track} ({len(track_jobs)} OPT-eligible openings)")
        lines.append("")
        lines.append("| Rank | Skill / Tool | Mentions | % of JDs |")
        lines.append("| :--- | :--- | :---: | :---: |")
        for idx, (skill, cnt) in enumerate(counts.most_common(15), start=1):
            pct = (cnt / len(track_jobs)) * 100
            lines.append(f"| {idx} | **{skill}** | {cnt} | {pct:.0f}% |")
        lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")