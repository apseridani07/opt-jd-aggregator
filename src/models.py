from dataclasses import dataclass, field
from typing import List


@dataclass
class JobPosting:
    job_key: str               # Unique dedupe key: "{ats}:{slug}:{job_id}"
    ats: str
    company: str
    title: str
    location: str
    department: str
    url: str
    posted_at: str
    compensation: str
    description_text: str
    # Enriched fields populated by analyzer.py
    role_track: str = ""
    seniority: str = ""
    sponsorship_status: str = ""
    sponsorship_notes: str = ""
    matched_skills: List[str] = field(default_factory=list)
    is_us: bool = False
    is_new: bool = True