import re
from typing import List, Tuple

from src.models import JobPosting

# Ordered by specificity so "Analytics Engineer" doesn't fall into "Data Analyst"
ROLE_PATTERNS: List[Tuple[str, List[str]]] = [
    ("AI/ML Engineer", [
        r"\bai\s+engineer\b", r"\bml\s+engineer\b", r"\bmachine\s+learning\s+engineer\b",
        r"\bapplied\s+ai\b", r"\bllm\s+engineer\b", r"\bmlops\b", r"\bapplied\s+scientist\b",
    ]),
    ("Data/Analytics Engineer", [
        r"\bdata\s+engineer\b", r"\banalytics\s+engineer\b", r"\bdata\s+platform\s+engineer\b",
        r"\bbig\s+data\s+engineer\b", r"\betl\s+developer\b",
    ]),
    ("Data Scientist", [
        r"\bdata\s+scientist\b", r"\bdecision\s+scientist\b", r"\bproduct\s+scientist\b",
        r"\bquantitative\s+analyst\b", r"\bmarketing\s+scientist\b",
    ]),
    ("Data/BI Analyst", [
        r"\bdata\s+analyst\b", r"\bbi\s+analyst\b", r"\bbusiness\s+intelligence\b",
        r"\bbie\b", r"\bproduct\s+analyst\b", r"\banalytics\s+specialist\b",
        r"\bmarketing\s+analyst\b", r"\boperations\s+analyst\b", r"\brisk\s+analyst\b",
    ]),
    ("Business Analyst", [
        r"\bbusiness\s+analyst\b", r"\bsystems\s+analyst\b", r"\bbusiness\s+systems\s+analyst\b",
        r"\bstrategy\s*(?:&|and)\s*operations\s+analyst\b", r"\bfinancial\s+analyst\b",
    ]),
]

SENIOR_BLOCKLIST = re.compile(
    r"\b(staff|principal|director|vp|vice\s+president|head\s+of|manager|lead|distinguished|architect|senior|sr\.?)\b",
    re.IGNORECASE,
)

ENTRY_BOOST = re.compile(
    r"\b(new\s+grad|university\s+grad|early\s+career|entry[\s\-]level|associate|junior|jr\.?|level\s*i\b|level\s*1\b|\bi\b)\b",
    re.IGNORECASE,
)

US_LOCATION_PATTERNS = re.compile(
    r"\b(united\s+states|usa|u\.s\.|remote\s*[\(\-]?\s*us|san\s+francisco|new\s+york|seattle|austin|"
    r"boston|chicago|los\s+angeles|denver|atlanta|phoenix|tempe|scottsdale|dallas|miami|washington,\s*dc|"
    r",\s*(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)\b)",
    re.IGNORECASE,
)

NON_US_ONLY_PATTERNS = re.compile(
    r"\b(london|dublin|toronto|vancouver|bengaluru|bangalore|hyderabad|tokyo|singapore|berlin|paris|sydney|amsterdam|stockholm|seoul|madrid|mexico\s+city|sao\s+paulo|tel\s+aviv)\b",
    re.IGNORECASE,
)

NO_SPONSORSHIP_PATTERNS = [
    (r"will\s+not\s+(?:be\s+able\s+to\s+)?sponsor", "Will not sponsor"),
    (r"unable\s+to\s+sponsor", "Unable to sponsor"),
    (r"do(?:es)?\s+not\s+(?:offer|provide)\s+(?:visa\s+)?sponsorship", "Does not provide sponsorship"),
    (r"without\s+(?:the\s+need\s+for\s+|requiring\s+)?(?:current\s+or\s+future\s+)?(?:visa\s+)?sponsorship", "Requires work auth without sponsorship"),
    (r"no\s+(?:visa\s+)?sponsorship", "No sponsorship"),
    (r"(?:u\.?s\.?\s+citizen(?:ship)?|us\s+person)\s+(?:is\s+)?required", "US Citizen / US Person required"),
    (r"active\s+(?:top\s+secret|secret|ts/sci)\s+clearance|security\s+clearance\s+required", "Security clearance required"),
    (r"\bitar\b|\bear\s+export\b", "ITAR/Export control restriction"),
]

SPONSOR_POSITIVE_PATTERNS = [
    (r"visa\s+sponsorship\s+(?:is\s+)?available", "Visa sponsorship available"),
    (r"h[\-\s]?1b", "Mentions H-1B"),
    (r"\bopt\b|\bstem\s+opt\b", "Mentions OPT"),
    (r"e[\-\s]?verify", "Mentions E-Verify"),
]

# Curated 2026-2027 Skill Taxonomy
SKILL_PATTERNS = {
    # Core Languages & Querying
    "SQL": r"\bsql\b",
    "Python": r"\bpython\b",
    "R": r"(?<![a-zA-Z0-9])R(?:\s+programming|\s*/\s*Python|\s*,\s*Python|\s+language)",
    "Scala": r"\bscala\b",
    "Git": r"\bgit\b|\bgithub\b",
    # BI & Visualization
    "Tableau": r"\btableau\b",
    "Power BI": r"\bpower\s*bi\b|\bdax\b",
    "Looker": r"\blooker\b|\blookml\b",
    "QuickSight": r"\bquicksight\b",
    "Excel": r"\bexcel\b",
    "Streamlit": r"\bstreamlit\b",
    # Data Warehouses & Lakehouses
    "Snowflake": r"\bsnowflake\b",
    "BigQuery": r"\bbigquery\b",
    "Databricks": r"\bdatabricks\b",
    "Redshift": r"\bredshift\b",
    "PostgreSQL": r"\bpostgres(?:ql)?\b",
    "Spark / PySpark": r"\b(?:py)?spark\b",
    "Delta Lake / Iceberg": r"\bdelta\s+lake\b|\biceberg\b|\bparquet\b",
    # Data Engineering & Analytics Engineering
    "dbt": r"\bdbt\b",
    "Airflow": r"\bairflow\b",
    "Prefect / Dagster": r"\bprefect\b|\bdagster\b",
    "Kafka / Streaming": r"\bkafka\b|\bkinesis\b|\bflink\b",
    "Data Modeling": r"\bdata\s+model(?:ing)?\b|\bstar\s+schema\b|\bdimensional\s+model",
    "Data Quality / Testing": r"\bgreat\s+expectations\b|\bdata\s+quality\b|\bdata\s+contracts?\b",
    # Cloud & DevOps / MLOps
    "AWS": r"\baws\b|\bamazon\s+web\s+services\b|\bs3\b",
    "GCP": r"\bgcp\b|\bgoogle\s+cloud\b",
    "Azure": r"\bazure\b",
    "Docker": r"\bdocker\b|\bcontainer(?:s|ization)?\b",
    "Kubernetes": r"\bkubernetes\b|\bk8s\b",
    "CI/CD": r"\bci/cd\b|\bgithub\s+actions\b|\bterraform\b",
    "FastAPI / APIs": r"\bfastapi\b|\brest\s+api\b",
    "MLflow": r"\bmlflow\b|\bweights\s*&\s*biases\b|\bwandb\b",
    # Statistics, Experimentation & ML
    "A/B Testing": r"\ba/b\s+test(?:ing)?\b|\bexperimentation\b",
    "Causal Inference": r"\bcausal\s+inference\b|\buplift\b|\bpropensity\b|\bdiff[\-\s]in[\-\s]diff",
    "Forecasting / Time Series": r"\bforecasting\b|\btime[\-\s]series\b",
    "scikit-learn": r"\bscikit[\-\s]?learn\b|\bsklearn\b",
    "XGBoost / LightGBM": r"\bxgboost\b|\blightgbm\b|\bcatboost\b",
    "PyTorch": r"\bpytorch\b",
    "TensorFlow": r"\btensorflow\b",
    # GenAI / LLM Stack
    "LLMs / GenAI": r"\bllm(?:s)?\b|\blarge\s+language\s+model|\bgenerative\s+ai\b|\bgenai\b",
    "RAG": r"\brag\b|\bretrieval[\-\s]augmented",
    "Vector DBs": r"\bvector\s+(?:db|database|search)\b|\bpgvector\b|\bpinecone\b|\bqdrant\b|\bchroma\b",
    "LangChain / LlamaIndex": r"\blangchain\b|\blanggraph\b|\bllamaindex\b",
    "AI Agents / Evals": r"\bagentic\b|\bai\s+agents?\b|\beval(?:uation)?\s+harness|\bhallucination",
    "Hugging Face": r"\bhugging\s*face\b|\btransformers\b",
    # Business Analyst Specific
    "Requirements (BRD/FRD)": r"\bbrd\b|\bfrd\b|\brequirements\s+gathering\b|\buser\s+stories\b",
    "Agile / JIRA": r"\bjira\b|\bagile\b|\bscrum\b",
    "UAT": r"\buat\b|\buser\s+acceptance\s+testing\b",
}

COMPILED_SKILLS = {
    skill: re.compile(pattern, re.IGNORECASE) for skill, pattern in SKILL_PATTERNS.items()
}


def classify_role(title: str) -> str:
    for track, patterns in ROLE_PATTERNS:
        for pat in patterns:
            if re.search(pat, title, re.IGNORECASE):
                return track
    return ""


def classify_seniority(title: str, desc: str) -> str:
    if re.search(r"\bintern\b|\binternship\b|\bco[\-\s]?op\b", title, re.IGNORECASE):
        return "Intern"
    if SENIOR_BLOCKLIST.search(title):
        return "Senior+"
    if ENTRY_BOOST.search(title):
        return "Entry/New Grad"
    # Check if JD asks for 0-3 years experience
    yoe_match = re.search(r"(\d+)\+?\s*(?:to|\-)?\s*\d*\s*years?\s+(?:of\s+)?experience", desc, re.IGNORECASE)
    if yoe_match and int(yoe_match.group(1)) >= 5:
        return "Mid-Senior (5+ YoE)"
    return "Entry/Mid"


def check_us_location(location: str) -> bool:
    if not location:
        return False
    if US_LOCATION_PATTERNS.search(location):
        return True
    if "remote" in location.lower() and not NON_US_ONLY_PATTERNS.search(location):
        return True
    return False


def screen_sponsorship(desc: str) -> Tuple[str, str]:
    red_flags = [label for pat, label in NO_SPONSORSHIP_PATTERNS if re.search(pat, desc, re.IGNORECASE)]
    if red_flags:
        return "NO_SPONSORSHIP_FLAG", "; ".join(red_flags)

    green_flags = [label for pat, label in SPONSOR_POSITIVE_PATTERNS if re.search(pat, desc, re.IGNORECASE)]
    if green_flags:
        return "EXPLICIT_SPONSOR", "; ".join(green_flags)

    return "LIKELY_OK", "No restrictions detected (verify on USCIS/E-Verify)"


def extract_skills(text: str) -> List[str]:
    return sorted([skill for skill, regex in COMPILED_SKILLS.items() if regex.search(text)])


def analyze_postings(
    postings: List[JobPosting],
    us_only: bool = True,
    exclude_senior: bool = True,
    exclude_interns: bool = True,
) -> List[JobPosting]:
    filtered: List[JobPosting] = []

    for job in postings:
        track = classify_role(job.title)
        if not track:
            continue

        job.role_track = track
        job.is_us = check_us_location(job.location)
        if us_only and not job.is_us:
            continue

        job.seniority = classify_seniority(job.title, job.description_text)
        if exclude_interns and job.seniority == "Intern":
            continue
        if exclude_senior and job.seniority in ("Senior+", "Mid-Senior (5+ YoE)"):
            continue

        status, notes = screen_sponsorship(job.description_text)
        job.sponsorship_status = status
        job.sponsorship_notes = notes
        job.matched_skills = extract_skills(f"{job.title} {job.description_text}")

        filtered.append(job)

    return filtered