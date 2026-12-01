

import re
import json
import urllib.parse
import urllib.request
import urllib.error
from datetime import datetime, timezone
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed


# ============================================================
# CONFIGURATION
# ============================================================

HOPIN_API = "https://api.hopinjobs.com/api"

# Job Opportunities API - keyless public job feed.
# Public endpoint is capped at 50 rows per request and
# does not require an API key.
JOA_API = "https://api.jobopportunitiesapi.org/public/jobs"
JOA_TIMEOUT = 4
JOA_LIMIT = 50

REQUEST_TIMEOUT = 4

# Maximum jobs returned to ResumePulse.
MAX_RESULTS = 50

# Internal processing pool.
MAX_POOL = 400

# Minimum resume/job match threshold used by the
# recommendation layer.
MIN_MATCH_SCORE = 30.0


# ============================================================
# DATE / SALARY DISPLAY HELPERS
# ============================================================

def calculate_posted_days(job):
    """Return the number of whole days since a job was posted."""

    existing = job.get("posted_days")
    if existing is not None:
        try:
            return max(0, int(float(existing)))
        except Exception:
            pass

    date_value = None
    for key in (
        "posted_at",
        "published_at",
        "date_posted",
        "posted_date",
        "created_at",
        "created_date",
        "date_created"
    ):
        value = job.get(key)
        if value:
            date_value = value
            break

    if date_value is None:
        raw = job.get("raw")
        if isinstance(raw, dict):
            for key in (
                "posted_at",
                "published_at",
                "date_posted",
                "posted_date",
                "created_at",
                "created_date",
                "date_created"
            ):
                value = raw.get(key)
                if value:
                    date_value = value
                    break

    if date_value is None:
        return None

    try:
        if isinstance(date_value, (int, float)):
            timestamp = float(date_value)
            if timestamp > 10_000_000_000:
                timestamp /= 1000
            posted_dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        else:
            text_value = str(date_value).strip()
            if text_value.endswith("Z"):
                text_value = text_value[:-1] + "+00:00"
            try:
                posted_dt = datetime.fromisoformat(text_value)
            except ValueError:
                posted_dt = datetime.strptime(text_value[:10], "%Y-%m-%d")

            if posted_dt.tzinfo is None:
                posted_dt = posted_dt.replace(tzinfo=timezone.utc)
            else:
                posted_dt = posted_dt.astimezone(timezone.utc)

        now = datetime.now(timezone.utc)
        return max(0, (now - posted_dt).days)

    except Exception:
        return None


def ensure_job_display_fields(job):
    """Ensure every source has the fields required by the job card."""

    job["posted_days"] = calculate_posted_days(job)

    salary_display = str(job.get("salary_display") or "").strip()
    salary = job.get("ctc_amount") or job.get("salary")
    stipend = job.get("stipend")

    # JOA can provide salary as a single source string even when
    # salary_min/salary_max are absent. Prefer that real source value.
    if (not salary_display or salary_display == "Salary not disclosed") and salary:
        job["salary_display"] = str(salary)
    elif (not salary_display or salary_display == "Salary not disclosed") and stipend:
        job["salary_display"] = f"Stipend: {stipend}"
    elif not salary_display:
        job["salary_display"] = "Salary not disclosed"

    # The UI expects apply_url/button_text, while the normalized API
    # structure stores application_url/application_label. Bridge them.
    if not job.get("apply_url") and job.get("application_url"):
        job["apply_url"] = job.get("application_url")

    if not job.get("button_text"):
        label = job.get("application_label")
        if label:
            job["button_text"] = label
        elif job.get("apply_url"):
            job["button_text"] = "Apply on Company Site"

    return job


# ============================================================
# LOCATION ALIASES
#
# These are ONLY common spelling/name variations.
# They are NOT a supported-city list.
#
# Any other city/state is handled dynamically.
# ============================================================

LOCATION_ALIASES = {

    "bangalore": [
        "bangalore",
        "bengaluru"
    ],

    "bengaluru": [
        "bangalore",
        "bengaluru"
    ],

    "bombay": [
        "mumbai"
    ],

    "mumbai": [
        "mumbai",
        "bombay"
    ],

    "calcutta": [
        "kolkata"
    ],

    "kolkata": [
        "kolkata",
        "calcutta"
    ],

    "madras": [
        "chennai"
    ],

    "chennai": [
        "chennai",
        "madras"
    ],

    "new delhi": [
        "new delhi",
        "delhi"
    ],

    "delhi": [
        "delhi",
        "new delhi"
    ],

    "gurgaon": [
        "gurgaon",
        "gurugram"
    ],

    "gurugram": [
        "gurgaon",
        "gurugram"
    ],

    "vadodara": [
        "vadodara",
        "baroda"
    ],

    "baroda": [
        "vadodara",
        "baroda"
    ]
}


# ============================================================
# ATS / APPLICATION DOMAINS
# ============================================================

ATS_DOMAINS = [

    "greenhouse.io",
    "lever.co",
    "workdayjobs.com",
    "myworkdayjobs.com",
    "ashbyhq.com",
    "smartrecruiters.com",
    "jobvite.com",
    "icims.com",
    "successfactors.com",
    "oraclecloud.com",
    "freshteam.com",
    "recruitee.com",
    "bamboohr.com",
    "applytojob.com",
    "wellfound.com",
    "workable.com",
    "hireology.com",
    "rippling.com",
    "taleo.net",
    "jobdiva.com",
    "jazz.co",
    "breezy.hr",
    "personio.com",
    "teamtailor.com",
    "recruitee.com"
]


# ============================================================
# SOCIAL / COMMUNITY DOMAINS
# ============================================================

SOCIAL_DOMAINS = [

    "linkedin.com",
    "lnkd.in",
    "facebook.com",
    "instagram.com",
    "twitter.com",
    "x.com",
    "t.me",
    "wa.me",
    "whatsapp.com"
]


# ============================================================
# GENERIC WEBSITE PATHS
# ============================================================

GENERIC_PATHS = [

    "",
    "/",
    "/home",
    "/about",
    "/about-us",
    "/contact",
    "/contact-us"
]


# ============================================================
# APPLICATION URL KEYWORDS
# ============================================================

APPLICATION_PATH_WORDS = [

    "apply",
    "application",
    "applications",
    "careers",
    "career",
    "jobs",
    "job",
    "vacancy",
    "vacancies",
    "recruitment",
    "join-us",
    "joinus",
    "work-with-us",
    "workwithus",
    "job-opening",
    "job-openings",
    "open-positions",
    "positions"
]


# ============================================================
# REQUEST HEADERS
# ============================================================

DEFAULT_HEADERS = {

    "User-Agent": (
        "Mozilla/5.0 "
        "(Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/153.0 Safari/537.36"
    ),

    "Accept": (
        "application/json,"
        "text/html,"
        "application/xhtml+xml"
    )
}


# ============================================================
# FETCH JSON
# ============================================================

def fetch_json(
    url,
    timeout=REQUEST_TIMEOUT
):
    """
    Safely fetch JSON from an API endpoint.

    Returns:
        dict/list on success
        None on failure
    """

    try:

        request = urllib.request.Request(
            url,
            headers=DEFAULT_HEADERS
        )

        with urllib.request.urlopen(
            request,
            timeout=timeout
        ) as response:

            raw = response.read().decode(
                "utf-8",
                errors="ignore"
            )

            if not raw:
                return None

            return json.loads(raw)

    except Exception:

        return None


# ============================================================
# FETCH HTML
# ============================================================

def fetch_html(
    url,
    timeout=REQUEST_TIMEOUT
):
    """
    Safely fetch an HTML page.

    Returns:
        HTML string
        empty string on failure
    """

    try:

        request = urllib.request.Request(
            url,
            headers=DEFAULT_HEADERS
        )

        with urllib.request.urlopen(
            request,
            timeout=timeout
        ) as response:

            return response.read().decode(
                "utf-8",
                errors="ignore"
            )

    except Exception:

        return ""


# ============================================================
# HOPIN FILTER CACHE
# ============================================================

@lru_cache(maxsize=1)
def get_hopin_filters():
    """
    Fetch Hopin's current filter values.

    Location values are discovered dynamically.
    """

    data = fetch_json(
        f"{HOPIN_API}/filters"
    )

    if not data:

        return {
            "location": [],
            "role": [],
            "industry": [],
            "work_type": []
        }

    filters = data.get(
        "filters",
        data
    )

    if not isinstance(
        filters,
        dict
    ):
        filters = {}

    return {

        "location": filters.get(
            "location",
            []
        ),

        "role": filters.get(
            "role",
            []
        ),

        "industry": filters.get(
            "industry",
            []
        ),

        "work_type": filters.get(
            "work_type",
            []
        )
    }


# ============================================================
# FILTER VALUE
# ============================================================

def filter_value(
    item
):
    """
    Handles both:

        "Pune, India"

    and:

        {
            "filter_value": "Pune, India"
        }
    """

    if isinstance(
        item,
        dict
    ):

        return str(
            item.get(
                "filter_value",
                item.get(
                    "value",
                    item.get(
                        "display_label",
                        ""
                    )
                )
            )
        ).strip()

    return str(
        item or ""
    ).strip()


# ============================================================
# FILTER LABEL
# ============================================================

def filter_label(
    item
):

    if isinstance(
        item,
        dict
    ):

        return str(
            item.get(
                "display_label",
                item.get(
                    "filter_value",
                    item.get(
                        "value",
                        ""
                    )
                )
            )
        ).strip()

    return str(
        item or ""
    ).strip()


# ============================================================
# GET SUPPORTED LOCATIONS
# ============================================================

def get_supported_locations():
    """
    Returns locations currently exposed by Hopin.

    This is informational only.

    ResumePulse does NOT limit users to this list.
    """

    filters = get_hopin_filters()

    locations = []

    for item in filters.get(
        "location",
        []
    ):

        value = filter_value(
            item
        )

        if value:

            locations.append(
                value
            )

    return sorted(
        set(locations),
        key=str.lower
    )


# ============================================================
# NORMALIZE LOCATION
# ============================================================

def normalize_location_input(
    location
):
    if not location:

        return ""

    text = str(
        location
    ).strip().lower()

    text = re.sub(
        r"[\t\r\n]+",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    text = text.strip(
        " ,"
    )

    return text


# ============================================================
# NORMALIZE GENERAL TEXT
# ============================================================

def normalize_text(
    text
):

    text = str(
        text or ""
    ).lower()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# LOCATION ALIASES
# ============================================================

def location_aliases(
    location
):
    """
    Return common aliases for a location.

    Unknown locations simply return themselves.
    """

    normalized = normalize_location_input(
        location
    )

    if not normalized:

        return []

    aliases = LOCATION_ALIASES.get(
        normalized
    )

    if aliases:

        return list(
            dict.fromkeys(
                aliases
            )
        )

    return [
        normalized
    ]


# ============================================================
# RESOLVE LOCATION AGAINST HOPIN FILTERS
# ============================================================

def resolve_location_values(
    location
):
    """Resolve common city names locally without calling Hopin /filters.

    The previous implementation made an extra network request to
    Hopin's /filters endpoint for every location search. For common
    Indian cities we already know the useful spellings, so build the
    likely Hopin values locally. Unknown locations still fall back to
    the user's own text.
    """

    if not location:
        return []

    aliases = location_aliases(location)
    values = []

    # One canonical city query keeps the normal path fast.
    # The broad fallback in get_jobs() handles cities whose indexed
    # spelling differs from the user's input.
    if aliases:
        clean = str(aliases[0]).strip()
        if clean:
            values.append(f"{clean.title()}, India")

    return values


# ============================================================
# REMOTE LOCATION
# ============================================================

def is_remote_location(
    location
):

    text = normalize_location_input(
        location
    )

    if not text:

        return False

    remote_patterns = [

        "remote",
        "work from home",
        "work-from-home",
        "wfh",
        "anywhere",
        "remote india",
        "india remote"
    ]

    return any(
        pattern in text
        for pattern in remote_patterns
    )


# ============================================================
# INDIA-WIDE LOCATION
# ============================================================

def is_india_wide_location(
    location
):
    """
    IMPORTANT:

    We deliberately DO NOT treat the word
    "india" by itself as India-wide.

    Therefore:

        Hyderabad, India

    is NOT considered:

        India-wide

    Valid India-wide examples:

        Pan India
        Anywhere in India
        Across India
        All India
        India - Multiple Locations
    """

    text = normalize_location_input(
        location
    )

    if not text:

        return False

    patterns = [

        "pan india",
        "pan-india",
        "panindia",
        "anywhere in india",
        "all india",
        "all-india",
        "across india",
        "nationwide",
        "india wide",
        "india-wide",
        "multiple locations in india",
        "multiple locations across india",
        "india multiple locations"
    ]

    return any(
        pattern in text
        for pattern in patterns
    )


# ============================================================
# LOCATION TOKENIZATION
# ============================================================

def location_tokens(
    location
):
    """
    Break location into useful tokens.

    Example:

        "Pune, Maharashtra, India"

    becomes:

        ["pune", "maharashtra", "india"]
    """

    text = normalize_location_input(
        location
    )

    if not text:

        return []

    text = re.sub(
        r"[|;/]+",
        ",",
        text
    )

    parts = [
        part.strip()
        for part in text.split(",")
        if part.strip()
    ]

    return parts


# ============================================================
# LOCATION MATCH
# ============================================================

def location_matches(
    job_location,
    requested_location
):
    """
    Determines whether a job belongs in a user's
    requested location search.

    For a city/state search:

        requested:
            Pune

        accepted:
            Pune
            Pune, India
            Pune, Maharashtra, India

        also accepted:
            Remote
            Pan India
            Anywhere in India

    But:

        Hyderabad, India

    will NOT match:

        Pune
    """

    if not requested_location:

        return True

    requested = normalize_location_input(
        requested_location
    )

    job_location_normalized = (
        normalize_location_input(
            job_location
        )
    )

    if not requested:
        return True

    if not job_location_normalized:
        return False

    # --------------------------------------------------------
    # Remote jobs
    # --------------------------------------------------------

    if is_remote_location(
        job_location_normalized
    ):

        return True

    # --------------------------------------------------------
    # India-wide jobs
    # --------------------------------------------------------

    if is_india_wide_location(
        job_location_normalized
    ):

        return True

    # --------------------------------------------------------
    # Exact requested location
    # --------------------------------------------------------

    aliases = location_aliases(
        requested
    )

    job_tokens = location_tokens(
        job_location_normalized
    )

    # Exact token matching is safer than:
    #
    # "pune" in "puneet..."
    #
    for alias in aliases:

        alias_normalized = normalize_location_input(
            alias
        )

        if not alias_normalized:
            continue

        if (
            job_location_normalized
            == alias_normalized
        ):

            return True

        if (
            job_location_normalized.startswith(
                alias_normalized + ","
            )
        ):

            return True

        if (
            alias_normalized
            in job_tokens
        ):

            return True

    # --------------------------------------------------------
    # Multi-part user input
    #
    # Example:
    #
    # Maharashtra
    #
    # should match:
    #
    # Pune, Maharashtra, India
    # --------------------------------------------------------

    requested_tokens = location_tokens(
        requested
    )

    if requested_tokens:

        for requested_token in requested_tokens:

            if requested_token in job_tokens:

                return True

    return False


# ============================================================
# CALCULATE LOCATION FLAGS
# ============================================================

def calculate_location_flags(
    job_location,
    requested_location
):

    if not requested_location:

        return {
            "exact_city_match": False,
            "remote_match": False,
            "india_wide_match": False,
            "location_match": True
        }

    requested = normalize_location_input(
        requested_location
    )

    job_location_normalized = (
        normalize_location_input(
            job_location
        )
    )

    aliases = location_aliases(
        requested
    )

    exact = False

    job_tokens = location_tokens(
        job_location_normalized
    )

    for alias in aliases:

        alias = normalize_location_input(
            alias
        )

        if not alias:
            continue

        if (
            job_location_normalized
            == alias
        ):

            exact = True
            break

        if (
            job_location_normalized.startswith(
                alias + ","
            )
        ):

            exact = True
            break

        if alias in job_tokens:

            exact = True
            break

    remote = is_remote_location(
        job_location_normalized
    )

    india_wide = is_india_wide_location(
        job_location_normalized
    )

    return {

        "exact_city_match": exact,

        "remote_match": remote,

        "india_wide_match": india_wide,

        "location_match": (
            exact
            or remote
            or india_wide
        )
    }


# ============================================================
# SLUGIFY
# ============================================================

def slugify(
    text
):

    text = str(
        text or ""
    ).lower()

    text = re.sub(
        r"[^a-z0-9]+",
        "-",
        text
    )

    text = re.sub(
        r"-+",
        "-",
        text
    )

    return text.strip(
        "-"
    )


# ============================================================
# BUILD HOPIN JOB URL
# ============================================================

def build_hopin_job_url(
    job
):
    """
    Build Hopin's public job page URL.

    This is used only as a fallback.

    It is NOT falsely presented as a company
    application URL.
    """

    job_id = job.get(
        "id"
    )

    if not job_id:

        return ""

    title = slugify(
        job.get(
            "title",
            "job"
        )
    )

    company = slugify(
        job.get(
            "company",
            ""
        )
    )

    if company:

        slug = (
            f"{title}-{company}-{job_id}"
        )

    else:

        slug = (
            f"{title}-{job_id}"
        )

    return (
        "https://hopinjobs.com/jobs/"
        + slug
    )


# ============================================================
# CLEAN URL
# ============================================================

def clean_url(
    url
):

    if not url:

        return ""

    url = str(
        url
    ).strip()

    url = url.strip(
        "\"'<>[](){}.,;"
    )

    if url.startswith(
        "www."
    ):

        url = (
            "https://"
            + url
        )

    return url


# ============================================================
# EXTRACT URLS FROM TEXT / HTML
# ============================================================

def extract_urls(
    text
):
    """
    Extract both:

    1. Normal URLs
    2. URLs inside href attributes

    This is important because job pages frequently
    contain:

        <a href="https://company.com/apply">

    without displaying the raw URL.
    """

    if not text:

        return []

    text = str(
        text
    )

    urls = []

    # --------------------------------------------------------
    # href="..."
    # --------------------------------------------------------

    href_pattern = re.compile(
        r"""href\s*=\s*["']([^"']+)["']""",
        re.IGNORECASE
    )

    for match in href_pattern.finditer(
        text
    ):

        url = clean_url(
            match.group(1)
        )

        if (
            url.startswith(
                "http://"
            )
            or url.startswith(
                "https://"
            )
            or url.startswith(
                "www."
            )
        ):

            urls.append(
                url
            )

    # --------------------------------------------------------
    # Normal URLs
    # --------------------------------------------------------

    url_pattern = re.compile(
        r"""
        https?://[^\s<>"']+
        |
        www\.[^\s<>"']+
        """,
        re.IGNORECASE |
        re.VERBOSE
    )

    for match in url_pattern.finditer(
        text
    ):

        url = clean_url(
            match.group(0)
        )

        if url:

            urls.append(
                url
            )

    # --------------------------------------------------------
    # Decode HTML entities
    # --------------------------------------------------------

    decoded_urls = []

    for url in urls:

        url = (
            url
            .replace(
                "&amp;",
                "&"
            )
            .replace(
                "&quot;",
                "\""
            )
        )

        decoded_urls.append(
            url
        )

    # --------------------------------------------------------
    # Deduplicate
    # --------------------------------------------------------

    final = []

    seen = set()

    for url in decoded_urls:

        normalized = url.rstrip(
            "/"
        ).lower()

        if normalized in seen:
            continue

        seen.add(
            normalized
        )

        final.append(
            url
        )

    return final


# ============================================================
# URL DOMAIN
# ============================================================

def get_url_domain(
    url
):

    if not url:

        return ""

    try:

        parsed = urllib.parse.urlparse(
            url
        )

        return (
            parsed.netloc
            .lower()
            .replace(
                "www.",
                ""
            )
        )

    except Exception:

        return ""


# ============================================================
# URL PATH
# ============================================================

def get_url_path(
    url
):

    if not url:

        return ""

    try:

        parsed = urllib.parse.urlparse(
            url
        )

        return (
            parsed.path
            .lower()
            .rstrip("/")
        )

    except Exception:

        return ""


# ============================================================
# IS HOPIN URL
# ============================================================

def is_hopin_url(
    url
):

    domain = get_url_domain(
        url
    )

    return (
        "hopinjobs.com"
        in domain
    )


# ============================================================
# IS LINKEDIN URL
# ============================================================

def is_linkedin_url(
    url
):

    domain = get_url_domain(
        url
    )

    return (
        "linkedin.com"
        in domain
        or domain == "lnkd.in"
    )


# ============================================================
# IS SOCIAL URL
# ============================================================

def is_social_url(
    url
):

    domain = get_url_domain(
        url
    )

    for social in SOCIAL_DOMAINS:

        if (
            social
            in domain
        ):

            return True

    return False


# ============================================================
# IS ATS URL
# ============================================================

def is_ats_url(
    url
):

    domain = get_url_domain(
        url
    )

    for ats in ATS_DOMAINS:

        if (
            ats
            in domain
        ):

            return True

    return False


# ============================================================
# IS APPLICATION PATH
# ============================================================

def is_application_path(
    url
):

    path = get_url_path(
        url
    )

    if not path:

        return False

    for word in APPLICATION_PATH_WORDS:

        if (
            word
            in path
        ):

            return True

    return False


# ============================================================
# CLASSIFY APPLICATION URL
# ============================================================

def classify_apply_url(
    url
):
    """
    URL priority:

        6 = ATS / direct application
        5 = company career/application page
        4 = LinkedIn job
        3 = LinkedIn post
        2 = company website / external page
        0 = invalid

    Important:

    A LinkedIn short URL is NOT labelled as
    a company application link.
    """

    url = clean_url(
        url
    )

    if not url:

        return {

            "rank": 0,
            "type": "none",
            "label": ""
        }

    parsed = urllib.parse.urlparse(
        url
    )

    domain = (
        parsed.netloc
        .lower()
        .replace(
            "www.",
            ""
        )
    )

    path = (
        parsed.path
        .lower()
        .rstrip("/")
    )

    full = (
        domain
        + path
    )

    if not domain:

        return {

            "rank": 0,
            "type": "none",
            "label": ""
        }

    # --------------------------------------------------------
    # Hopin itself is not an external application URL.
    # --------------------------------------------------------

    if (
        "hopinjobs.com"
        in domain
    ):

        return {

            "rank": 0,
            "type": "hopin",
            "label": ""
        }

    # --------------------------------------------------------
    # LinkedIn
    # --------------------------------------------------------

    if (
        "linkedin.com"
        in domain
        or domain == "lnkd.in"
    ):

        # LinkedIn job
        if (
            "/jobs/"
            in path
            or "/job/"
            in path
        ):

            return {

                "rank": 4,
                "type": "linkedin_job",
                "label": "Apply on LinkedIn"
            }

        # LinkedIn post
        return {

            "rank": 3,
            "type": "linkedin_post",
            "label": "View LinkedIn Post"
        }

    # --------------------------------------------------------
    # Other social/community links
    # --------------------------------------------------------

    if is_social_url(
        url
    ):

        return {

            "rank": 2,
            "type": "external",
            "label": "View Application"
        }

    # --------------------------------------------------------
    # ATS
    # --------------------------------------------------------

    if is_ats_url(
        url
    ):

        return {

            "rank": 6,
            "type": "external_application",
            "label": "Apply on Company Site"
        }

    # --------------------------------------------------------
    # Application-looking company URL
    # --------------------------------------------------------

    if is_application_path(
        url
    ):

        return {

            "rank": 5,
            "type": "external_application",
            "label": "Apply on Company Site"
        }

    # --------------------------------------------------------
    # Generic company website
    #
    # This is still a direct company URL, but we should
    # NOT falsely say that the exact page is an application.
    # --------------------------------------------------------

    if domain:

        return {

            "rank": 2,
            "type": "company_website",
            "label": "Visit Company Site"
        }

    return {

        "rank": 0,
        "type": "none",
        "label": ""
    }


# ============================================================
# CHOOSE BEST APPLICATION URL
# ============================================================

def choose_best_application_url(
    urls
):

    candidates = []

    for url in urls:

        info = classify_apply_url(
            url
        )

        if info.get(
            "rank",
            0
        ) <= 0:

            continue

        candidates.append({

            "url": url,

            **info
        })

    if not candidates:

        return {

            "application_url": "",
            "application_type": "none",
            "application_label": "",
            "application_rank": 0
        }

    candidates.sort(
        key=lambda item: (
            item.get(
                "rank",
                0
            )
        ),
        reverse=True
    )

    best = candidates[0]

    return {

        "application_url": best.get(
            "url",
            ""
        ),

        "application_type": best.get(
            "type",
            "none"
        ),

        "application_label": best.get(
            "label",
            ""
        ),

        "application_rank": best.get(
            "rank",
            0
        )
    }


# ============================================================
# EXTRACT URLS FROM JOB OBJECT
# ============================================================

def extract_job_urls(
    job
):
    """
    Collect URLs exposed directly by the API.
    """

    urls = []

    possible_fields = [

        "apply_url",
        "application_url",
        "applicationUrl",
        "applyUrl",

        "source_url",
        "sourceUrl",

        "job_url",
        "jobUrl",

        "url",

        "company_url",
        "companyUrl",

        "company_website",
        "companyWebsite",

        "website",
        "website_url",
        "websiteUrl",

        "career_url",
        "careerUrl"
    ]

    for field in possible_fields:

        value = job.get(
            field
        )

        if not value:

            continue

        if isinstance(
            value,
            str
        ):

            urls.extend(
                extract_urls(
                    value
                )
            )

    description = job.get(
        "description",
        ""
    )

    urls.extend(
        extract_urls(
            description
        )
    )

    return list(
        dict.fromkeys(
            urls
        )
    )


# ============================================================
# SEARCH HOPIN PAGE FOR EXTERNAL LINKS
# ============================================================

def find_external_links_from_hopin_page(
    job
):
    """
    Inspect the public Hopin job page.

    Used only when the API/description does not already
    expose a useful external URL.
    """

    page_url = build_hopin_job_url(
        job
    )

    if not page_url:

        return []

    html = fetch_html(
        page_url
    )

    if not html:

        return []

    urls = extract_urls(
        html
    )

    external = []

    for url in urls:

        if is_hopin_url(
            url
        ):

            continue

        external.append(
            url
        )

    return list(
        dict.fromkeys(
            external
        )
    )


# ============================================================
# RESOLVE APPLICATION INFORMATION
# ============================================================

def resolve_application_info(
    job,
    inspect_hopin_page=False
):
    """
    Resolve the most useful external application URL.

    Priority:

        1. Direct ATS/application URL from API
        2. Direct company career URL from API
        3. URL inside description
        4. URL found on Hopin page
        5. Hopin job page fallback

    No URL is invented.
    """

    urls = extract_job_urls(
        job
    )

    # --------------------------------------------------------
    # First try URLs already exposed by API/description.
    # --------------------------------------------------------

    external_urls = []

    for url in urls:

        if is_hopin_url(
            url
        ):

            continue

        external_urls.append(
            url
        )

    result = choose_best_application_url(
        external_urls
    )

    if result.get(
        "application_url"
    ):

        return result

    # --------------------------------------------------------
    # Inspect Hopin page only when necessary.
    # --------------------------------------------------------

    if inspect_hopin_page:

        page_urls = (
            find_external_links_from_hopin_page(
                job
            )
        )

        result = choose_best_application_url(
            page_urls
        )

        if result.get(
            "application_url"
        ):

            return result

    # --------------------------------------------------------
    # Final honest fallback.
    # --------------------------------------------------------

    hopin_url = build_hopin_job_url(
        job
    )

    if hopin_url:

        return {

            "application_url": hopin_url,

            "application_type": "hopin",

            "application_label": "View Job",

            "application_rank": 1
        }

    return {

        "application_url": "",

        "application_type": "none",

        "application_label": "",

        "application_rank": 0
    }


# ============================================================
# BUILD JOB API URL
# ============================================================

def build_jobs_api_url(
    location=None,
    work_type=None,
    is_unofficial=True
):

    params = {

        "is_unofficial": str(
            is_unofficial
        ).lower()
    }

    if location:

        params[
            "location"
        ] = location

    if work_type:

        params[
            "work_type"
        ] = work_type

    return (
        f"{HOPIN_API}/jobs?"
        + urllib.parse.urlencode(
            params
        )
    )


# ============================================================
# EXTRACT JOB LIST FROM API RESPONSE
# ============================================================

def extract_jobs_from_response(
    data
):

    if not data:

        return []

    if isinstance(
        data,
        list
    ):

        return data

    if not isinstance(
        data,
        dict
    ):

        return []

    possible_keys = [

        "jobs",
        "data",
        "results",
        "items"
    ]

    for key in possible_keys:

        value = data.get(
            key
        )

        if isinstance(
            value,
            list
        ):

            return value

    return []


# ============================================================
# DEDUPLICATE JOB COLLECTION
# ============================================================

def add_jobs_to_collection(
    collected,
    jobs
):

    for job in jobs:

        if not isinstance(
            job,
            dict
        ):

            continue

        job_id = job.get(
            "id"
        )

        if job_id:

            key = (
                "id",
                str(job_id)
            )

        else:

            key = (

                "fallback",

                normalize_text(
                    job.get(
                        "title",
                        ""
                    )
                ),

                normalize_text(
                    job.get(
                        "company",
                        ""
                    )
                ),

                normalize_text(
                    job.get(
                        "location",
                        ""
                    )
                )
            )

        collected[
            key
        ] = job


# ============================================================
# FETCH BROAD JOB POOL
# ============================================================

def fetch_broad_jobs(
    work_type=None,
    is_unofficial=True
):
    """
    Fetch the broad collection from Hopin.

    This is the important fallback for arbitrary locations.

    Example:

        Maharashtra

    may not exist as an exact Hopin filter value.

    In that case we fetch the broad collection and locally
    identify jobs whose location contains Maharashtra.
    """

    url = build_jobs_api_url(
        work_type=work_type,
        is_unofficial=is_unofficial
    )

    data = fetch_json(
        url
    )

    return extract_jobs_from_response(
        data
    )



# ============================================================
# JOB OPPORTUNITIES API
# ============================================================

def fetch_job_opportunities_jobs(
    role=None,
    location=None,
    remote_only=False,
    limit=JOA_LIMIT
):
    """Fetch India jobs from the keyless JOA public feed."""

    params = {
        "country": "IN",
        "limit": min(int(limit or JOA_LIMIT), JOA_LIMIT),
        "include_description": "true"
    }

    if role:
        params["q"] = str(role).strip()

    requested = normalize_location_input(location)

    if requested and not remote_only:
        city_candidate = requested.split(",")[0].strip()
        if city_candidate:
            params["city"] = city_candidate

    if remote_only:
        params["remote"] = "remote"

    try:
        query = urllib.parse.urlencode(params)
        url = JOA_API + "?" + query
        data = fetch_json(url, timeout=JOA_TIMEOUT)

        if not isinstance(data, dict):
            return []

        jobs = data.get("data", [])
        return jobs if isinstance(jobs, list) else []

    except Exception as e:
        print(f"[JOA] API error: {e}")
        return []


def fetch_joa_city_aliases(location):
    """Return city spellings that should be queried for JOA."""
    requested = normalize_location_input(location)
    if not requested:
        return []

    city = requested.split(",")[0].strip()
    aliases = LOCATION_ALIASES.get(city, [city])
    return list(dict.fromkeys(aliases))


def normalize_job_opportunities_job(
    job
):
    """
    Normalize one Job Opportunities API record into the
    structure already used by ResumePulse.
    """

    if not isinstance(
        job,
        dict
    ):
        return None

    job_id = (
        job.get("id")
        or job.get("slug")
        or ""
    )

    title = (
        job.get("title")
        or "Unknown Position"
    )

    company = (
        job.get("company")
        or "Unknown Company"
    )

    location = (
        job.get("location")
        or ""
    )

    description = (
        job.get("description")
        or ""
    )

    work_model = (
        job.get("remote")
        or job.get("work_model")
        or ""
    )

    employment_type = (
        job.get("employment_type")
        or ""
    )

    salary_min = (
        job.get("salary_min")
        if job.get("salary_min") is not None
        else job.get("salary_min_annual_eur")
    )

    salary_max = (
        job.get("salary_max")
        if job.get("salary_max") is not None
        else job.get("salary_max_annual_eur")
    )

    salary_currency = (
        job.get("salary_currency")
        or ""
    )

    salary_period = (
        job.get("salary_period")
        or ""
    )

    salary_source = (
        job.get("salary_source")
        or ""
    )

    # Keep a ready-to-render salary string for the UI.
    # Never invent a salary when the source did not provide one.
    salary_display = "Salary not disclosed"

    if salary_min is not None or salary_max is not None:
        currency = str(salary_currency or "").strip()
        period = str(salary_period or "").strip()
        symbol = {
            "INR": "₹",
            "USD": "$",
            "EUR": "€",
            "GBP": "£"
        }.get(currency, currency)

        def format_salary(value):
            try:
                number = float(value)
                if number.is_integer():
                    return f"{int(number):,}"
                return f"{number:,.2f}"
            except Exception:
                return str(value)

        if salary_min is not None and salary_max is not None:
            if salary_min == salary_max:
                salary_display = f"{symbol}{format_salary(salary_min)}"
            else:
                salary_display = (
                    f"{symbol}{format_salary(salary_min)} - "
                    f"{symbol}{format_salary(salary_max)}"
                )
        elif salary_min is not None:
            salary_display = f"From {symbol}{format_salary(salary_min)}"
        else:
            salary_display = f"Up to {symbol}{format_salary(salary_max)}"

        if period:
            salary_display += f" / {period}"

    # Some JOA rows expose salary as a single string rather than
    # salary_min/salary_max. Use it when it is a real source value.
    salary_text = job.get("salary")
    if (salary_display == "Salary not disclosed") and salary_text:
        salary_display = str(salary_text).strip()

    application_url = (
        job.get("apply_url")
        or job.get("url")
        or ""
    )

    # The API's apply_url is the preserved employer/source
    # application destination. We still classify it so the UI
    # gets the appropriate label for ATS/company pages.
    application_info = choose_best_application_url(
        [application_url]
    )

    if application_url and not application_info.get(
        "application_url"
    ):

        application_info = {
            "application_url": application_url,
            "application_type": "external_application",
            "application_label": "Apply on Company Site",
            "application_rank": 6
        }

    remote = str(
        work_model
        or ""
    ).lower() in {
        "remote",
        "fully_remote",
        "remote_only"
    }

    country = str(
        job.get(
            "country",
            ""
        )
    ).upper()

    city = str(
        job.get(
            "city",
            ""
        )
    )

    normalized = {

        "id": f"joa-{job_id}",

        "title": str(
            title
        ).strip(),

        "company": str(
            company
        ).strip(),

        "location": str(
            location
        ).strip(),

        "city": city,

        "country": country,

        "description": str(
            description
        ).strip(),

        "work_type": str(
            work_model
        ).strip(),

        "employment_type": str(
            employment_type
        ).strip(),

        "salary_min": salary_min,

        "salary_max": salary_max,

        "salary_currency": str(
            salary_currency
        ).strip(),

        "salary_period": str(
            salary_period
        ).strip(),

        "salary_source": str(
            salary_source
        ).strip(),

        "salary_display": salary_display,

        "salary": job.get(
            "salary"
        ),

        "apply_url": application_info.get("application_url", ""),

        "button_text": application_info.get("application_label", ""),

        "employer_website": job.get(
            "employer_website",
            ""
        ),

        "posted_at": (
            job.get("posted_at")
            or job.get("published_at")
            or job.get("date_posted")
            or job.get("created_at")
        ),

        "source": "Job Opportunities API",

        "source_url": (
            "https://jobopportunitiesapi.org"
        ),

        "raw": job,

        "remote_match": remote,

        "joa_remote": remote
    }

    normalized.update(
        application_info
    )

    return normalized


def search_job_opportunities_for_roles(
    roles,
    location=None,
    include_remote=True
):
    """Fetch a small number of broad JOA pools and match roles locally.

    Do not issue one API request per role. That was the main reason
    recommendations could take 20-30 seconds when a resume produced
    many suitable roles. JOA already returns descriptions/titles, so
    the ResumePulse matching layer can rank the broad city pool locally.
    """

    if not roles:
        return []

    city_aliases = fetch_joa_city_aliases(location)
    tasks = []

    if location:
        # Usually one or two requests (e.g. Bangalore/Bengaluru).
        for city in city_aliases:
            tasks.append(("local_broad", city, False))
    else:
        tasks.append(("role_broad", None, False))

    # Remote is supplementary, not the primary city result.
    if include_remote:
        tasks.append(("remote_broad", None, True))

    def run_task(task):
        kind, city, remote_only = task
        return fetch_job_opportunities_jobs(
            role=None,
            location=city,
            remote_only=remote_only,
            limit=JOA_LIMIT
        )

    results = []

    # At most a few independent calls, so this remains fast without
    # creating the previous burst of role-by-role API requests.
    with ThreadPoolExecutor(max_workers=min(3, max(1, len(tasks)))) as executor:
        futures = [executor.submit(run_task, task) for task in tasks]
        for future in as_completed(futures):
            try:
                results.extend(future.result())
            except Exception as e:
                print(f"[JOA] parallel request failed: {e}")

    final = []
    seen = set()

    for raw_job in results:
        normalized = normalize_job_opportunities_job(raw_job)
        if not normalized:
            continue

        if normalized.get("country") and normalized.get("country") != "IN":
            continue

        key = (
            normalize_text(normalized.get("title", "")),
            normalize_text(normalized.get("company", "")),
            normalize_text(normalized.get("location", ""))
        )

        if key in seen:
            continue

        seen.add(key)
        final.append(normalized)

    return final


# ============================================================
# GET JOBS
# ============================================================

def get_jobs(
    location=None,
    work_type=None,
    is_unofficial=True,
    include_remote=True,
    include_india_wide=True,
    roles=None
):
    """
    Main job collection function.

    Location strategy:

    1. Try Hopin's exact dynamic location filters.
    2. If the requested location is not found there,
       fetch the broad job collection and locally match
       the requested city/state.
    3. Add remote jobs.
    4. Add India-wide jobs.
    5. Apply strict location filtering.
    6. Sort:
           exact location
           remote
           India-wide
    7. Resolve application links.
    """

    collected = {}

    requested_location = (
        normalize_location_input(
            location
        )
    )

    # ========================================================
    # CASE 1
    # No location supplied
    # ========================================================

    if not requested_location:

        jobs = fetch_broad_jobs(
            work_type=work_type,
            is_unofficial=is_unofficial
        )

        add_jobs_to_collection(
            collected,
            jobs
        )

    # ========================================================
    # CASE 2
    # Location supplied
    # ========================================================

    else:

        # ----------------------------------------------------
        # STEP 1-3: Hopin requests in parallel.
        #
        # The old implementation waited for exact -> broad -> remote
        # sequentially. With several API calls this could easily add
        # 20-30 seconds. These requests are independent.
        # ----------------------------------------------------

        resolved_locations = resolve_location_values(
            requested_location
        )

        hopin_tasks = []

        for exact_location in resolved_locations:
            hopin_tasks.append((
                "exact",
                build_jobs_api_url(
                    location=exact_location,
                    work_type=work_type,
                    is_unofficial=is_unofficial
                )
            ))

        # Do not fetch Hopin's huge broad feed for normal city searches.
        # It is slow and usually adds unrelated cities. If no exact
        # location value is available, use one broad request instead.
        if not resolved_locations:
            hopin_tasks.append((
                "broad",
                build_jobs_api_url(
                    work_type=work_type,
                    is_unofficial=is_unofficial
                )
            ))


        broad_jobs = []

        def fetch_hopin_task(task):
            kind, url = task
            return kind, extract_jobs_from_response(
                fetch_json(url)
            )

        with ThreadPoolExecutor(
            max_workers=min(6, len(hopin_tasks))
        ) as executor:
            futures = [
                executor.submit(fetch_hopin_task, task)
                for task in hopin_tasks
            ]

            for future in as_completed(futures):
                try:
                    kind, fetched_jobs = future.result()
                except Exception as e:
                    print(f"[Hopin] parallel request failed: {e}")
                    continue

                if kind == "broad":
                    broad_jobs = fetched_jobs

                if kind == "exact":
                    add_jobs_to_collection(
                        collected,
                        fetched_jobs
                    )
                    continue

                if kind == "broad":
                    for job in fetched_jobs:
                        if location_matches(
                            job.get("location", ""),
                            requested_location
                        ):
                            add_jobs_to_collection(
                                collected,
                                [job]
                            )
                    continue


        # If the exact Hopin filters returned nothing, make one broad
        # fallback request for arbitrary/poorly indexed cities. This is
        # conditional so normal searches stay fast.
        exact_count = sum(
            1
            for job in collected.values()
            if job.get("exact_city_match", False)
        )

        if exact_count == 0:
            try:
                fallback_jobs = extract_jobs_from_response(
                    fetch_json(
                        build_jobs_api_url(
                            work_type=work_type,
                            is_unofficial=is_unofficial
                        )
                    )
                )

                for job in fallback_jobs:
                    if location_matches(
                        job.get("location", ""),
                        requested_location
                    ):
                        add_jobs_to_collection(
                            collected,
                            [job]
                        )
            except Exception as e:
                print(f"[Hopin] broad fallback failed: {e}")

        # ----------------------------------------------------
        # STEP 4
        # India-wide jobs
        # ----------------------------------------------------

        if include_india_wide:

            for job in broad_jobs:

                job_location = str(
                    job.get(
                        "location",
                        ""
                    )
                )

                description = normalize_text(
                    job.get(
                        "description",
                        ""
                    )
                )

                india_wide = (
                    is_india_wide_location(
                        job_location
                    )
                    or
                    "pan india"
                    in description
                    or
                    "pan-india"
                    in description
                    or
                    "anywhere in india"
                    in description
                    or
                    "across india"
                    in description
                    or
                    "all india"
                    in description
                )

                if india_wide:

                    add_jobs_to_collection(
                        collected,
                        [job]
                    )

    # ========================================================
    # JOB OPPORTUNITIES API SUPPLEMENT
    #
    # JOA is India-only and employer-source focused. It is used
    # to supplement Hopin with structured India jobs and direct
    # application destinations.
    # ========================================================

    if roles:

        joa_jobs = search_job_opportunities_for_roles(
            roles,
            location=location,
            include_remote=include_remote
        )

        for job in joa_jobs:

            # Use a stable source-specific id.
            collected[
                job.get("id")
            ] = job

    # ========================================================
    # CONVERT TO LIST
    # ========================================================

    jobs = list(
        collected.values()
    )

    # ========================================================
    # APPLY LOCATION FLAGS
    # ========================================================

    filtered_jobs = []

    for job in jobs:

        job_location = job.get(
            "location",
            ""
        )

        flags = calculate_location_flags(
            job_location,
            requested_location
        )

        job.update(
            flags
        )

        # ----------------------------------------------------
        # IMPORTANT:
        #
        # If user searched for a location, DO NOT allow random
        # city jobs through.
        #
        # Only:
        #
        # exact requested location
        # remote
        # India-wide
        #
        # are accepted.
        # ----------------------------------------------------

        if requested_location:

            if not job.get(
                "location_match",
                False
            ):

                continue

        filtered_jobs.append(
            job
        )

    jobs = filtered_jobs

    # ========================================================
    # LOCATION PRIORITY
    #
    # Exact location > Remote > India-wide
    # ========================================================

    def location_priority(
        job
    ):

        if job.get(
            "exact_city_match",
            False
        ):

            return 30

        if job.get(
            "remote_match",
            False
        ):

            return 20

        if job.get(
            "india_wide_match",
            False
        ):

            return 10

        return 0

    jobs.sort(
        key=location_priority,
        reverse=True
    )

    # ========================================================
    # LIMIT INTERNAL POOL
    # ========================================================

    jobs = jobs[
        :MAX_POOL
    ]

    # ========================================================
    # APPLICATION URL RESOLUTION
    #
    # First try API/description URLs.
    #
    # Only inspect Hopin pages when no useful direct URL
    # was found.
    # ========================================================

    # Number of Hopin pages we are willing to inspect.
    # Direct URLs from the API/description are handled immediately.
    # For Hopin-only jobs, inspect a limited number in parallel.
    #
    # The previous version inspected up to 80 pages sequentially.
    # That was a major source of the remaining 8-10 second delay.
    MAX_PAGE_INSPECTIONS = 0

    hopin_jobs_to_inspect = []
    direct_updates = []

    for job in jobs:

        # Job Opportunities API already provides the preserved
        # application destination. Do not crawl its job page.
        if job.get("source") == "Job Opportunities API":
            continue

        direct_info = resolve_application_info(
            job,
            inspect_hopin_page=False
        )

        # ----------------------------------------------------
        # If a real external URL exists, use it immediately.
        # ----------------------------------------------------

        if direct_info.get(
            "application_type"
        ) != "hopin":

            job.update(
                direct_info
            )

            continue

        # ----------------------------------------------------
        # No external URL found yet.
        # Queue only the best-positioned Hopin jobs for page
        # inspection. The rest keep the honest Hopin fallback.
        # ----------------------------------------------------

        if len(hopin_jobs_to_inspect) < MAX_PAGE_INSPECTIONS:
            hopin_jobs_to_inspect.append(job)
        else:
            job.update(direct_info)

    # --------------------------------------------------------
    # Inspect Hopin pages concurrently.
    #
    # This keeps the job pool large while avoiding a long
    # sequential chain of HTML requests.
    # --------------------------------------------------------

    if hopin_jobs_to_inspect:

        def inspect_one_hopin_job(job):
            return job, resolve_application_info(
                job,
                inspect_hopin_page=True
            )

        with ThreadPoolExecutor(
            max_workers=min(8, len(hopin_jobs_to_inspect))
        ) as executor:

            futures = [
                executor.submit(
                    inspect_one_hopin_job,
                    job
                )
                for job in hopin_jobs_to_inspect
            ]

            for future in as_completed(futures):

                try:
                    job, page_info = future.result()
                    job.update(page_info)

                except Exception as e:
                    print(
                        f"[Hopin] page inspection failed: {e}"
                    )

    # ========================================================
    # NORMALIZE UI DISPLAY FIELDS
    # ========================================================

    for job in jobs:
        ensure_job_display_fields(job)

    # ========================================================
    # FRESHNESS FILTER
    #
    # Do not recommend stale listings. A job can still exist at its
    # source after weeks/months, but for recommendations we only keep
    # listings posted within the last 30 days.
    # ========================================================

    MAX_JOB_AGE_DAYS = 30
    fresh_jobs = []

    for job in jobs:
        posted_days = job.get("posted_days")
        if isinstance(posted_days, (int, float)) and posted_days > MAX_JOB_AGE_DAYS:
            continue
        fresh_jobs.append(job)

    jobs = fresh_jobs

    # ========================================================
    # RETURN
    # ========================================================

    return jobs


# ============================================================
# ROLE KEYWORDS
# ============================================================

ROLE_KEYWORDS = {

    "React Developer": [
        "react",
        "react developer",
        "frontend",
        "front end"
    ],

    "Frontend Developer": [
        "frontend",
        "front end",
        "react",
        "javascript"
    ],

    "Full Stack Developer": [
        "full stack",
        "full-stack"
    ],

    "Backend Developer": [
        "backend",
        "back-end"
    ],

    "Python Developer": [
        "python developer",
        "python",
        "django",
        "flask"
    ],

    "Java Developer": [
        "java developer",
        "java",
        "spring",
        "spring boot"
    ],

    "Software Engineer": [
        "software engineer",
        "software developer"
    ],

    "Data Analyst": [
        "data analyst",
        "data analysis",
        "analytics"
    ],

    "Data Scientist": [
        "data scientist",
        "data science"
    ],

    "Machine Learning Engineer": [
        "machine learning",
        "ml engineer"
    ],

    "AI Engineer": [
        "ai engineer",
        "artificial intelligence"
    ],

    "NLP Engineer": [
        "nlp",
        "natural language processing"
    ],

    "DevOps Engineer": [
        "devops",
        "devops engineer"
    ],

    "Cloud Engineer": [
        "cloud engineer",
        "cloud computing"
    ],

    "Cybersecurity Analyst": [
        "cybersecurity",
        "cyber security",
        "security analyst"
    ],

    "Network Engineer": [
        "network engineer",
        "networking"
    ],

    "QA/Test Engineer": [
        "qa",
        "quality assurance",
        "test engineer",
        "software testing"
    ],

    "Database Developer": [
        "database developer",
        "database"
    ],

    "UI/UX Designer": [
        "ui/ux",
        "ui ux",
        "ux designer",
        "ui designer"
    ],

    "Business Analyst": [
        "business analyst",
        "business analysis"
    ],

    "Operations Executive": [
        "operations executive",
        "operations"
    ],

    "Business Development Executive": [
        "business development"
    ],

    "Sales Executive": [
        "sales executive",
        "sales"
    ],

    "Marketing Executive": [
        "marketing executive",
        "digital marketing"
    ],

    "Customer Success Executive": [
        "customer success",
        "customer support"
    ],

    "Project Coordinator": [
        "project coordinator",
        "project coordination"
    ],

    "Project Manager": [
        "project manager",
        "project management"
    ],

    "HR Executive": [
        "hr executive",
        "human resources"
    ],

    "HR Intern": [
        "hr intern"
    ],

    "Talent Acquisition": [
        "talent acquisition",
        "recruitment"
    ],

    "Recruitment Specialist": [
        "recruitment specialist",
        "recruiter"
    ],

    "HR Generalist": [
        "hr generalist"
    ],

    "HR Coordinator": [
        "hr coordinator"
    ],

    "Accountant": [
        "accountant",
        "accounting"
    ],

    "Accounts Executive": [
        "accounts executive",
        "accounts"
    ],

    "Finance Executive": [
        "finance executive"
    ],

    "Financial Analyst": [
        "financial analyst",
        "financial analysis"
    ],

    "Audit Associate": [
        "audit associate",
        "auditing"
    ],

    "Banking/Finance Operations": [
        "banking",
        "finance operations"
    ],

    "Content Writer": [
        "content writer",
        "content writing",
        "copywriter"
    ],

    "Graphic Designer": [
        "graphic designer",
        "graphic design"
    ],

    "Academic Counselor": [
        "academic counselor",
        "student counselor"
    ],

    "Teacher/Trainer": [
        "teacher",
        "trainer",
        "training"
    ],

    "Administrative Executive": [
        "administrative executive",
        "administration"
    ]
}


# ============================================================
# NORMALIZE ROLE
# ============================================================

def normalize_role_name(
    role
):

    role = str(
        role or ""
    ).strip().lower()

    role = re.sub(
        r"\s+",
        " ",
        role
    )

    return role


# ============================================================
# JOB MATCHES ROLE
# ============================================================

def job_matches_role(
    job,
    role
):

    role_normalized = normalize_role_name(
        role
    )

    keywords = ROLE_KEYWORDS.get(
        role,
        []
    )

    if not keywords:

        keywords = [
            role_normalized
        ]

    text = " ".join([

        str(
            job.get(
                "title",
                ""
            )
        ),

        str(
            job.get(
                "description",
                ""
            )
        ),

        str(
            job.get(
                "role_type",
                ""
            )
        ),

        str(
            job.get(
                "industry",
                ""
            )
        )
    ]).lower()

    # --------------------------------------------------------
    # Prefer title / role_type matches.
    # --------------------------------------------------------

    title_text = " ".join([

        str(
            job.get(
                "title",
                ""
            )
        ),

        str(
            job.get(
                "role_type",
                ""
            )
        )
    ]).lower()

    for keyword in keywords:

        keyword = keyword.lower()

        if keyword in title_text:

            return True

    # --------------------------------------------------------
    # Fallback to complete job text.
    # --------------------------------------------------------

    for keyword in keywords:

        keyword = keyword.lower()

        if keyword in text:

            return True

    return False


# ============================================================
# SEARCH JOBS FOR RESUME ROLES
# ============================================================

def search_jobs_for_roles(
    suitable_roles,
    location=None,
    work_type=None
):
    """
    Main function imported by job_recommendations.py.

    suitable_roles can be:

        [
            {
                "role": "Python Developer",
                "score": 90
            }
        ]

    OR:

        [
            "Python Developer",
            "Backend Developer"
        ]
    """

    if not suitable_roles:

        return []

    # ========================================================
    # EXTRACT ROLE NAMES
    # ========================================================

    role_names = []

    for role_item in suitable_roles:

        if isinstance(
            role_item,
            dict
        ):

            role_name = role_item.get(
                "role"
            )

        else:

            role_name = role_item

        if role_name:

            role_names.append(
                str(
                    role_name
                )
            )

    role_names = list(
        dict.fromkeys(
            role_names
        )
    )

    if not role_names:

        return []

    # ========================================================
    # GET JOBS
    # ========================================================

    jobs = get_jobs(

        location=location,

        work_type=work_type,

        is_unofficial=True,

        include_remote=False,

        include_india_wide=True,

        roles=role_names
    )

    if not jobs:

        return []

    # ========================================================
    # ROLE MATCHING
    # ========================================================

    role_matched = []

    role_unmatched = []

    for job in jobs:

        matched_roles = []

        for role in role_names:

            if job_matches_role(
                job,
                role
            ):

                matched_roles.append(
                    role
                )

        job[
            "matched_roles"
        ] = matched_roles

        if matched_roles:

            role_matched.append(
                job
            )

        else:

            role_unmatched.append(
                job
            )

    # ========================================================
    # CANDIDATE POOL
    #
    # If enough role-specific jobs exist, use those.
    #
    # If there are very few, keep other jobs because the
    # ResumePulse matching engine can still evaluate them.
    # ========================================================

    if len(
        role_matched
    ) >= 20:

        candidates = role_matched

    else:

        candidates = (
            role_matched
            + role_unmatched
        )

    # ========================================================
    # LOCATION PRIORITY
    # ========================================================

    def location_priority(
        job
    ):

        if job.get(
            "exact_city_match",
            False
        ):

            return 30

        if job.get(
            "remote_match",
            False
        ):

            return 20

        if job.get(
            "india_wide_match",
            False
        ):

            return 10

        return 0

    # ========================================================
    # ROLE PRIORITY
    # ========================================================

    def role_priority(
        job
    ):

        return (
            len(
                job.get(
                    "matched_roles",
                    []
                )
            )
            * 10
        )

    # ========================================================
    # APPLICATION PRIORITY
    # ========================================================

    def application_priority(
        job
    ):

        return int(
            job.get(
                "application_rank",
                0
            )
        )

    # ========================================================
    # RECENCY
    # ========================================================

    def recency_priority(
        job
    ):

        posted_days = job.get(
            "posted_days"
        )

        try:

            return -float(
                posted_days
            )

        except Exception:

            return -9999

    # ========================================================
    # SORT
    #
    # Location is most important.
    # Role alignment comes next.
    # Application availability then helps.
    # Recency is last.
    # ========================================================

    candidates.sort(

        key=lambda job: (

            location_priority(
                job
            ),

            role_priority(
                job
            ),

            application_priority(
                job
            ),

            recency_priority(
                job
            )
        ),

        reverse=True
    )

    # ========================================================
    # DEDUPLICATE
    # ========================================================

    final = []

    seen = set()

    for job in candidates:

        job_id = job.get(
            "id"
        )

        if job_id:

            key = (
                "id",
                str(job_id)
            )

        else:

            key = (

                "fallback",

                normalize_text(
                    job.get(
                        "title",
                        ""
                    )
                ),

                normalize_text(
                    job.get(
                        "company",
                        ""
                    )
                ),

                normalize_text(
                    job.get(
                        "location",
                        ""
                    )
                )
            )

        if key in seen:

            continue

        seen.add(
            key
        )

        final.append(
            job
        )

        if len(
            final
        ) >= MAX_RESULTS:

            break

    return final


# ============================================================
# SIMPLE API TEST
# ============================================================

if __name__ == "__main__":

    print()
    print(
        "=============================================="
    )
    print(
        "ResumePulse Hopin + Job Opportunities API"
    )
    print(
        "=============================================="
    )
    print()

    # --------------------------------------------------------
    # Dynamic locations
    # --------------------------------------------------------

    locations = get_supported_locations()

    print(
        "Dynamic Hopin locations found:",
        len(locations)
    )

    print()
    print(
        "First 30 locations:"
    )

    for location in locations[:30]:

        print(
            " -",
            location
        )

    # --------------------------------------------------------
    # Test locations
    # --------------------------------------------------------

    test_locations = [

        "Pune",
        "Hyderabad",
        "Chennai",
        "Jammu",
        "Akola",
        "Maharashtra"
    ]

    for test_location in test_locations:

        print()
        print(
            f"Testing location: {test_location}"
        )

        jobs = get_jobs(
            location=test_location
        )

        print(
            "Jobs returned:",
            len(jobs)
        )

        for job in jobs[:5]:

            print(
                "  -",
                job.get(
                    "title",
                    ""
                ),
                "|",
                job.get(
                    "company",
                    ""
                ),
                "|",
                job.get(
                    "location",
                    ""
                ),
                "|",
                job.get(
                    "application_label",
                    ""
                )
            )

    print()
    print(
        "=============================================="
    )
# ============================================================
# FAST LOCAL-FIRST OVERRIDE
# ============================================================
# This definition intentionally replaces the older multi-call get_jobs().
# It is kept here so the rest of ResumePulse remains unchanged.


# ============================================================
# FAST GET JOBS V3
# ============================================================
# Local + remote source requests are started together. Remote results
# are only used when the local pool is small, preserving the previous
# result-selection behavior while removing the sequential 4-call wait.
_JOB_CACHE = {}
_JOB_CACHE_TTL = 45.0
_JOB_CACHE_LOCK = __import__("threading").Lock()


def get_jobs(
    location=None,
    work_type=None,
    is_unofficial=True,
    include_remote=True,
    include_india_wide=True,
    roles=None
):
    """Fast local-first collector with parallel source requests and short TTL cache."""
    import time

    requested = normalize_location_input(location)
    cache_key = (
        str(requested or "").strip().lower(),
        str(work_type or "").strip().lower(),
        bool(is_unofficial),
        bool(include_remote),
        bool(include_india_wide),
        bool(roles),
    )

    now = time.monotonic()
    with _JOB_CACHE_LOCK:
        cached = _JOB_CACHE.get(cache_key)
        if cached and now - cached[0] < _JOB_CACHE_TTL:
            # Return copies so later matching/display changes cannot mutate cache.
            return [dict(j) for j in cached[1]]

    collected = {}

    def add_normalized(job):
        if not isinstance(job, dict):
            return
        key = job.get("id") or job.get("url") or job.get("application_url")
        if key:
            collected[str(key)] = job

    def fetch_hopin_local(canonical):
        try:
            url = build_jobs_api_url(
                location=canonical,
                work_type=work_type,
                is_unofficial=is_unofficial
            )
            return extract_jobs_from_response(fetch_json(url))
        except Exception as e:
            print(f"[FAST JOBS] Hopin local failed: {e}")
            return []

    def fetch_joa_local(city):
        if not roles:
            return []
        try:
            return [
                normalize_job_opportunities_job(raw)
                for raw in fetch_job_opportunities_jobs(
                    role=None, location=city, remote_only=False, limit=JOA_LIMIT
                )
            ]
        except Exception as e:
            print(f"[FAST JOBS] JOA local failed: {e}")
            return []

    def fetch_hopin_remote():
        if not include_remote:
            return []
        try:
            return extract_jobs_from_response(
                fetch_json(build_jobs_api_url(work_type="Remote", is_unofficial=is_unofficial))
            )
        except Exception as e:
            print(f"[FAST JOBS] Hopin remote failed: {e}")
            return []

    def fetch_joa_remote():
        if not include_remote or not roles:
            return []
        try:
            return [
                normalize_job_opportunities_job(raw)
                for raw in fetch_job_opportunities_jobs(
                    role=None, location=None, remote_only=True, limit=JOA_LIMIT
                )
            ]
        except Exception as e:
            print(f"[FAST JOBS] JOA remote failed: {e}")
            return []

    if requested:
        city = requested.split(",")[0].strip()
        canonical = {
            "bangalore": "Bengaluru, India",
            "bengaluru": "Bengaluru, India",
            "mumbai": "Mumbai, India",
            "bombay": "Mumbai, India",
            "pune": "Pune, India",
            "delhi": "Delhi, India",
            "new delhi": "Delhi, India",
            "gurgaon": "Gurugram, India",
            "gurugram": "Gurugram, India",
            "hyderabad": "Hyderabad, India",
            "chennai": "Chennai, India",
            "kolkata": "Kolkata, India",
            "noida": "Noida, India",
        }.get(city.lower(), requested)

        # Start ALL potential source calls together. We still discard remote
        # results when the local pool is large, exactly as before.
        tasks = {
            "hopin_local": (fetch_hopin_local, (canonical,)),
            "joa_local": (fetch_joa_local, (city,)),
        }
        if include_remote:
            tasks["hopin_remote"] = (fetch_hopin_remote, ())
            if roles:
                tasks["joa_remote"] = (fetch_joa_remote, ())

        results = {}
        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            futures = {
                executor.submit(fn, *args): name
                for name, (fn, args) in tasks.items()
            }
            for future in as_completed(futures):
                name = futures[future]
                try:
                    results[name] = future.result()
                except Exception as e:
                    print(f"[FAST JOBS] {name} failed: {e}")
                    results[name] = []

        for job in results.get("hopin_local", []):
            if location_matches(job.get("location", ""), requested):
                add_normalized(job)

        for job in results.get("joa_local", []):
            if job and location_matches(job.get("location", ""), requested):
                add_normalized(job)

        # Preserve the old fallback rule: remote is only added when the
        # local pool is genuinely small. The requests were already running
        # in parallel, so this adds essentially no extra network wait.
        if include_remote and len(collected) < 15:
            for job in results.get("hopin_remote", []):
                if is_remote_location(job.get("location", "")):
                    add_normalized(job)
            if len(collected) < 30:
                for job in results.get("joa_remote", []):
                    if job and job.get("remote_match"):
                        add_normalized(job)

    else:
        tasks = {"hopin": (lambda: fetch_broad_jobs(work_type=work_type, is_unofficial=is_unofficial), ())}
        if roles:
            tasks["joa"] = (lambda: [
                normalize_job_opportunities_job(raw)
                for raw in fetch_job_opportunities_jobs(limit=JOA_LIMIT)
            ], ())
        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            futures = {executor.submit(fn, *args): name for name, (fn, args) in tasks.items()}
            for future in as_completed(futures):
                try:
                    for job in future.result() or []:
                        if job:
                            add_normalized(job)
                except Exception as e:
                    print(f"[FAST JOBS] broad source failed: {e}")

    jobs = list(collected.values())

    filtered = []
    for job in jobs:
        flags = calculate_location_flags(job.get("location", ""), requested)
        job.update(flags)
        if requested and not job.get("location_match", False):
            continue
        filtered.append(job)

    # No page crawling. These operations are local field normalization only.
    for job in filtered:
        if job.get("source") == "Job Opportunities API":
            ensure_job_display_fields(job)
            continue
        info = resolve_application_info(job, inspect_hopin_page=False)
        job.update(info)
        ensure_job_display_fields(job)

    fresh = []
    for job in filtered:
        days = job.get("posted_days")
        if isinstance(days, (int, float)) and days > 30:
            continue
        fresh.append(job)

    def priority(job):
        if job.get("exact_city_match"):
            return 30
        if job.get("remote_match"):
            return 20
        if job.get("india_wide_match"):
            return 10
        return 0

    fresh.sort(key=lambda j: (
        priority(j),
        j.get("application_rank", 0),
        -(j.get("posted_days") if isinstance(j.get("posted_days"), (int, float)) else 9999)
    ), reverse=True)
    fresh = fresh[:MAX_POOL]

    with _JOB_CACHE_LOCK:
        _JOB_CACHE[cache_key] = (time.monotonic(), [dict(j) for j in fresh])

    return fresh
