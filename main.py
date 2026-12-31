import argparse
from pathlib import Path
import yaml

from src.analyzer import analyze_postings
from src.fetchers import fetch_all_companies
from src.storage import export_csv, export_skill_report, sync_sqlite


def main() -> None:
    parser = argparse.ArgumentParser(description="OPT-Friendly ATS JD Aggregator & Skill Analyzer")
    parser.add_argument("--config", default="config/companies.yaml", help="Path to companies YAML")
    parser.add_argument("--all-locations", action="store_true", help="Include non-US jobs")
    parser.add_argument("--include-senior", action="store_true", help="Include Senior/Staff/Manager roles")
    parser.add_argument("--include-interns", action="store_true", help="Include Internships")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        companies = yaml.safe_load(f)["companies"]

    print(f"Fetching live postings from {len(companies)} companies...\n")
    raw_jobs = fetch_all_companies(companies)

    print(f"\nTotal raw postings fetched: {len(raw_jobs)}")
    filtered_jobs = analyze_postings(
        raw_jobs,
        us_only=not args.all_locations,
        exclude_senior=not args.include_senior,
        exclude_interns=not args.include_interns,
    )

    out_dir = Path("outputs")
    sync_sqlite(filtered_jobs, out_dir / "jobs_history.sqlite")
    export_csv(filtered_jobs, out_dir / "jobs_filtered.csv")
    export_skill_report(filtered_jobs, out_dir / "skill_trends.md")

    eligible_cnt = sum(1 for j in filtered_jobs if j.sponsorship_status != "NO_SPONSORSHIP_FLAG")
    new_cnt = sum(1 for j in filtered_jobs if j.is_new and j.sponsorship_status != "NO_SPONSORSHIP_FLAG")

    print("\n=== DONE ===")
    print(f"Matching target roles:  {len(filtered_jobs)}")
    print(f"OPT-friendly roles:     {eligible_cnt} ({new_cnt} NEW since last run)")
    print(f"CSV apply sheet saved:  {out_dir / 'jobs_filtered.csv'}")
    print(f"Skill trend report:     {out_dir / 'skill_trends.md'}")


if __name__ == "__main__":
    main()