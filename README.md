# OPT-Friendly Tech Job Aggregator & Live Skill-Trend Analyzer

## Problem & Impact
International STEM graduates (OPT / STEM OPT) spend hours manually filtering job boards only to hit late-stage work authorization restrictions, while generic career guides lag behind real-time skill demand. This automated Python ETL pipeline ingests live job descriptions directly from public ATS APIs (**Greenhouse**, **Ashby**, and **Lever**), screens roles for US sponsorship signals, tracks brand-new openings daily in **SQLite**, and generates a live skill-frequency report across **Data/BI Analyst**, **Business Analyst**, **Data/Analytics Engineer**, **Data Scientist**, and **AI/ML Engineer** tracks.

## Architecture

```mermaid
flowchart LR
    A[config/companies.yaml<br/>E-Verify / H-1B Sponsors] --> B[Multi-ATS Fetchers<br/>Greenhouse · Ashby · Lever]
    B --> C[NLP Classifier &<br/>OPT Sponsorship Screener]
    C --> D[(SQLite State Store<br/>New vs. Seen Deduplication)]
    D --> E[outputs/jobs_filtered.csv<br/>Prioritized Apply Tracker]
    D --> F[outputs/skill_trends.md<br/>Live Skill Frequency Report]
```

## Key Features
- **Multi-ATS API Ingestion:** Normalizes disparate schemas across Greenhouse, Ashby, and Lever public JSON endpoints with retry/backoff handling (`urllib3.Retry`) and HTML sanitization (`BeautifulSoup`).
- **Role & Seniority Classification:** Maps job titles into 5 target data/AI tracks and filters by US locations and entry/early-career seniority.
- **Sponsorship Screening:** Regex-based NLP rules flag citizenship, clearance, and no-sponsorship restrictions (`NO_SPONSORSHIP_FLAG`) vs. sponsor-friendly openings (`EXPLICIT_SPONSOR`, `LIKELY_OK`).
- **Stateful Deduplication:** Persists previously seen job keys in SQLite so repeat runs automatically surface newly posted openings (`NEW`) at the top of the export.
- **Live Skill Market Intelligence:** Extracts a 40+ skill taxonomy per posting and publishes percentage breakdowns in [`outputs/skill_trends.md`](outputs/skill_trends.md).

## Engineering Trade-Offs & Results
- **Public ATS APIs over Browser Scraping:** Eliminated CAPTCHA failures and brittle DOM selectors by querying official public JSON endpoints directly, cutting runtime to ~15–30 seconds across 20+ companies.
- **Lightweight SQLite State Store:** Chose embedded SQLite over an external database so the pipeline runs zero-config locally or inside a GitHub Actions runner.
- **Latest Run Snapshot (2026-12-30):** Scanned 22 sponsoring companies -> **66** matching US early-career roles -> **64** OPT-friendly openings (**35** AI/ML Engineer, **10** Data Scientist, **10** Data/BI Analyst, **8** Data/Analytics Engineer, **1** Business Analyst).

## Tech Stack
- **Language:** Python 3
- **Libraries:** `requests`, `beautifulsoup4`, `PyYAML`, `sqlite3`

## Project Structure
```text
opt-jd-aggregator/
├── config/
│   └── companies.yaml       # Configurable list of ATS boards & slugs
├── src/
│   ├── models.py            # Unified JobPosting dataclass
│   ├── fetchers.py          # Greenhouse, Ashby, and Lever API clients
│   ├── analyzer.py          # Role/seniority classifier, OPT screener, skill NLP
│   └── storage.py           # SQLite deduplication, CSV & Markdown exporters
├── outputs/
│   └── skill_trends.md      # Auto-generated live skill demand report
├── main.py                  # CLI entry point
└── requirements.txt
```

## Quick Start
```bash
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1       # Windows PowerShell
# source .venv/bin/activate        # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the aggregator (default: US-only, entry/early-career roles)
python main.py
```

### CLI Flags
| Flag | Behavior |
| :--- | :--- |
| `python main.py` | US-only, entry/early-career roles (default) |
| `python main.py --include-senior` | Includes Senior/Staff/Manager postings for broader skill trend analysis |
| `python main.py --all-locations` | Includes international openings |
| `python main.py --include-interns` | Includes internship postings |

## Live Output
View the latest live skill-demand tables in [**`outputs/skill_trends.md`**](outputs/skill_trends.md).