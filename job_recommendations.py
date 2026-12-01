import re
from job_api import search_jobs_for_roles


# ============================================================
# ROLE → SKILLS
# ============================================================

ROLE_SKILLS = {

    # ========================================================
    # TECH
    # ========================================================

    "React Developer": [
        "react",
        "javascript",
        "html",
        "css"
    ],

    "Frontend Developer": [
        "javascript",
        "react",
        "html",
        "css"
    ],

    "Full Stack Developer": [
        "javascript",
        "react",
        "node.js",
        "python",
        "flask",
        "sql",
        "mongodb"
    ],

    "Backend Developer": [
        "python",
        "java",
        "node.js",
        "sql",
        "rest api",
        "mongodb"
    ],

    "Python Developer": [
        "python",
        "flask",
        "django"
    ],

    "Java Developer": [
        "java",
        "spring",
        "spring boot",
        "sql"
    ],

    "Software Engineer": [
        "python",
        "java",
        "javascript",
        "c++",
        "sql"
    ],

    "Data Analyst": [
        "python",
        "sql",
        "excel",
        "power bi",
        "data analysis"
    ],

    "Data Scientist": [
        "python",
        "sql",
        "machine learning",
        "statistics",
        "pandas",
        "numpy"
    ],

    "Machine Learning Engineer": [
        "python",
        "machine learning",
        "scikit-learn",
        "tensorflow",
        "pytorch"
    ],

    "AI Engineer": [
        "python",
        "machine learning",
        "deep learning",
        "nlp",
        "pytorch"
    ],

    "NLP Engineer": [
        "python",
        "nlp",
        "machine learning",
        "deep learning",
        "bert"
    ],

    "DevOps Engineer": [
        "docker",
        "kubernetes",
        "aws",
        "linux",
        "jenkins",
        "git"
    ],

    "Cloud Engineer": [
        "aws",
        "azure",
        "cloud",
        "docker",
        "linux"
    ],

    "Cybersecurity Analyst": [
        "cybersecurity",
        "security",
        "network security",
        "siem",
        "vulnerability",
        "firewall"
    ],

    "Network Engineer": [
        "networking",
        "routing",
        "switching",
        "cisco",
        "vpn",
        "firewall"
    ],

    "QA/Test Engineer": [
        "testing",
        "selenium",
        "pytest",
        "automation testing",
        "quality assurance"
    ],

    "Database Developer": [
        "sql",
        "mysql",
        "postgresql",
        "oracle",
        "database"
    ],

    "UI/UX Designer": [
        "figma",
        "ui/ux",
        "user experience",
        "wireframing",
        "prototyping"
    ],

    # ========================================================
    # BUSINESS / CORPORATE
    # ========================================================

    "Business Analyst": [
        "business analysis",
        "requirements",
        "sql",
        "excel",
        "documentation",
        "power bi"
    ],

    "Operations Executive": [
        "operations",
        "excel",
        "communication",
        "reporting",
        "process management"
    ],

    "Business Development Executive": [
        "business development",
        "sales",
        "lead generation",
        "communication",
        "crm"
    ],

    "Sales Executive": [
        "sales",
        "communication",
        "lead generation",
        "negotiation",
        "crm"
    ],

    "Marketing Executive": [
        "marketing",
        "digital marketing",
        "social media",
        "seo",
        "content marketing",
        "analytics"
    ],

    "Customer Success Executive": [
        "customer success",
        "customer support",
        "communication",
        "crm",
        "client management"
    ],

    "Project Coordinator": [
        "project management",
        "coordination",
        "documentation",
        "communication",
        "excel"
    ],

    "Project Manager": [
        "project management",
        "stakeholder management",
        "planning",
        "communication",
        "leadership"
    ],

    # ========================================================
    # HR
    # ========================================================

    "HR Executive": [
        "hr",
        "recruitment",
        "onboarding",
        "hr operations",
        "payroll",
        "excel"
    ],

    "HR Intern": [
        "hr",
        "recruitment",
        "onboarding",
        "communication",
        "excel"
    ],

    "Talent Acquisition": [
        "hr",
        "talent acquisition",
        "recruitment",
        "sourcing",
        "interviewing",
        "communication"
    ],

    "Recruitment Specialist": [
        "hr",
        "recruitment",
        "sourcing",
        "interviewing",
        "candidate screening",
        "communication"
    ],

    "HR Generalist": [
        "hr",
        "hr operations",
        "onboarding",
        "employee relations",
        "payroll",
        "recruitment"
    ],

    "HR Coordinator": [
        "hr",
        "hr operations",
        "recruitment",
        "onboarding",
        "communication",
        "excel"
    ],

    # ========================================================
    # FINANCE / ACCOUNTS
    # ========================================================

    "Accountant": [
        "accounting",
        "bookkeeping",
        "tally",
        "gst",
        "excel",
        "accounts payable",
        "accounts receivable"
    ],

    "Accounts Executive": [
        "accounting",
        "accounts",
        "tally",
        "gst",
        "excel",
        "invoicing"
    ],

    "Finance Executive": [
        "finance",
        "accounting",
        "excel",
        "financial reporting",
        "budgeting"
    ],

    "Financial Analyst": [
        "financial analysis",
        "excel",
        "financial modeling",
        "accounting",
        "forecasting"
    ],

    "Audit Associate": [
        "audit",
        "accounting",
        "compliance",
        "excel",
        "taxation"
    ],

    "Banking/Finance Operations": [
        "banking",
        "finance",
        "operations",
        "kyc",
        "excel",
        "documentation"
    ],

    # ========================================================
    # OTHER COMMON CORPORATE ROLES
    # ========================================================

    "Content Writer": [
        "content writing",
        "copywriting",
        "proofreading",
        "seo",
        "communication"
    ],

    "Graphic Designer": [
        "graphic design",
        "photoshop",
        "illustrator",
        "canva",
        "figma"
    ],

    "Academic Counselor": [
        "counseling",
        "communication",
        "student counseling",
        "admissions"
    ],

    "Teacher/Trainer": [
        "teaching",
        "training",
        "communication",
        "curriculum"
    ],

    "Administrative Executive": [
        "administration",
        "documentation",
        "ms office",
        "excel",
        "communication"
    ]
}


# ============================================================
# ALL SKILLS
# ============================================================

ALL_SKILLS = sorted(
    set(
        skill
        for skills in ROLE_SKILLS.values()
        for skill in skills
    )
)


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_text(text):

    if not text:
        return ""

    text = str(text).lower()

    replacements = {

        # Programming / Web
        "react.js": "react",
        "react js": "react",

        "nodejs": "node.js",
        "node js": "node.js",

        "mongo db": "mongodb",

        "java script": "javascript",

        "restful api": "rest api",
        "restful apis": "rest api",

        # ML / Data
        "scikit learn": "scikit-learn",
        "scikit4learn": "scikit-learn",

        "powerbi": "power bi",
        "power-bi": "power bi",

        "machine-learning": "machine learning",

        "deep-learning": "deep learning",

        "artificial intelligence": "ai",

        # HR
        "human resources": "hr",
        "human resource": "hr",

        "talent-acquisition": "talent acquisition",

        "interview coordination": "interviewing",
        "interview scheduling": "interviewing",

        "human resources operations": "hr operations",
        "human resource operations": "hr operations",

        # Office
        "microsoft excel": "excel",
        "ms excel": "excel",

        # UI/UX
        "user experience": "user experience",
        "user interface": "ui",

        # Common variants
        "accounts payable": "accounts payable",
        "accounts receivable": "accounts receivable",

        "business development": "business development",

        "customer relationship management": "crm",

        "quality assurance": "quality assurance"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ============================================================
# SKILL EXTRACTION
# ============================================================

def extract_resume_skills(text):

    text = normalize_text(text)

    if not text:
        return []

    found = []

    for skill in ALL_SKILLS:

        skill_normalized = normalize_text(
            skill
        )

        # Special handling for C++
        if skill_normalized == "c++":

            pattern = (
                r"(?<![a-z0-9])"
                r"c\+\+"
                r"(?![a-z0-9])"
            )

        else:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(skill_normalized)
                + r"(?![a-z0-9])"
            )

        if re.search(
            pattern,
            text
        ):
            found.append(skill)

    return sorted(
        set(found)
    )


# ============================================================
# SUITABLE ROLES
# ============================================================

def determine_suitable_roles(resume_text):

    resume_text_normalized = normalize_text(
        resume_text
    )

    resume_skills = set(
        extract_resume_skills(
            resume_text
        )
    )

    if not resume_skills:
        return []

    results = []

    # --------------------------------------------------------
    # Role-specific evidence
    # --------------------------------------------------------

    role_evidence = {

        # TECH
        "React Developer": [
            "react",
            "frontend",
            "react developer"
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
            "back-end",
            "api"
        ],

        "Python Developer": [
            "python developer",
            "python development"
        ],

        "Java Developer": [
            "java developer",
            "java development",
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
            "artificial intelligence",
            "machine learning"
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
            "software testing",
            "test engineer"
        ],

        "Database Developer": [
            "database developer",
            "database development"
        ],

        "UI/UX Designer": [
            "ui/ux",
            "ui ux",
            "ux designer",
            "ui designer"
        ],

        # BUSINESS
        "Business Analyst": [
            "business analyst",
            "business analysis"
        ],

        "Operations Executive": [
            "operations executive",
            "operations"
        ],

        "Business Development Executive": [
            "business development",
            "business development executive"
        ],

        "Sales Executive": [
            "sales executive",
            "sales"
        ],

        "Marketing Executive": [
            "marketing executive",
            "digital marketing",
            "marketing"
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

        # HR
        "HR Executive": [
            "hr executive",
            "human resources executive"
        ],

        "HR Intern": [
            "hr intern",
            "human resources intern"
        ],

        "Talent Acquisition": [
            "talent acquisition",
            "talent acquisition specialist"
        ],

        "Recruitment Specialist": [
            "recruitment specialist",
            "recruiter",
            "recruitment"
        ],

        "HR Generalist": [
            "hr generalist",
            "human resources generalist"
        ],

        "HR Coordinator": [
            "hr coordinator",
            "human resources coordinator"
        ],

        # FINANCE
        "Accountant": [
            "accountant",
            "accounting",
            "bookkeeper",
            "bookkeeping"
        ],

        "Accounts Executive": [
            "accounts executive",
            "accounts department"
        ],

        "Finance Executive": [
            "finance executive",
            "finance"
        ],

        "Financial Analyst": [
            "financial analyst",
            "financial analysis"
        ],

        "Audit Associate": [
            "audit associate",
            "auditing",
            "audit"
        ],

        "Banking/Finance Operations": [
            "banking",
            "banking operations",
            "finance operations"
        ],

        # OTHER
        "Content Writer": [
            "content writer",
            "content writing",
            "copywriter",
            "copywriting"
        ],

        "Graphic Designer": [
            "graphic designer",
            "graphic design"
        ],

        "Academic Counselor": [
            "academic counselor",
            "student counselor",
            "counseling"
        ],

        "Teacher/Trainer": [
            "teacher",
            "trainer",
            "training",
            "teaching"
        ],

        "Administrative Executive": [
            "administrative executive",
            "administration",
            "admin executive"
        ]
    }

    # --------------------------------------------------------
    # Calculate suitable roles
    # --------------------------------------------------------

    for role, required in ROLE_SKILLS.items():

        required = set(
            required
        )

        matched = (
            resume_skills
            .intersection(
                required
            )
        )

        if not matched:
            continue

        # Base skill coverage
        score = (
            len(matched)
            / len(required)
        ) * 100

        evidence_terms = role_evidence.get(
            role,
            []
        )

        evidence_count = 0

        for term in evidence_terms:

            if term in resume_text_normalized:

                evidence_count += 1

        # Evidence bonus
        if evidence_count > 0:

            score += min(
                evidence_count * 5,
                10
            )

        score = min(
            score,
            100
        )

        results.append({

            "role": role,

            "score": round(
                score,
                1
            ),

            "matched_skills": sorted(
                matched
            ),

            "required_skills": sorted(
                required
            )
        })

    # --------------------------------------------------------
    # Sort highest role score first
    # --------------------------------------------------------

    results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return results[:8]


# ============================================================
# JOB MATCH
# ============================================================

def calculate_job_match(
    resume_text,
    job_text,
    resume_skills=None
):

    if resume_skills is None:

        resume_skills = set(
            extract_resume_skills(
                resume_text
            )
        )

    job_skills = set(
        extract_resume_skills(
            job_text
        )
    )

    # --------------------------------------------------------
    # Skill match
    # --------------------------------------------------------

    matched = (
        resume_skills
        .intersection(
            job_skills
        )
    )

    if job_skills:

        skill_score = (
            len(matched)
            / len(job_skills)
        ) * 100

    else:

        skill_score = 0

    # --------------------------------------------------------
    # Text overlap
    # --------------------------------------------------------

    resume_words = set(
        normalize_text(
            resume_text
        ).split()
    )

    job_words = set(
        normalize_text(
            job_text
        ).split()
    )

    if job_words:

        overlap = (
            len(
                resume_words
                .intersection(
                    job_words
                )
            )
            / len(job_words)
        ) * 100

    else:

        overlap = 0

    overlap = min(
        overlap,
        100
    )

    # --------------------------------------------------------
    # Final matching score
    # --------------------------------------------------------

    final_score = (
        skill_score * 0.70
        + overlap * 0.30
    )

    return {

        "match_score": round(
            min(
                max(
                    final_score,
                    0
                ),
                100
            ),
            1
        ),

        "skill_score": round(
            skill_score,
            1
        ),

        "text_score": round(
            overlap,
            1
        ),

        "matched_skills": sorted(
            matched
        ),

        "missing_skills": sorted(
            job_skills
            - resume_skills
        ),

        "job_skills": sorted(
            job_skills
        )
    }


# ============================================================
# ROLE MATCH
# ============================================================

def role_match_score(
    job,
    suitable_roles
):
    """
    Strict job-role relevance check.

    A job is considered relevant when:
        1. Its title explicitly matches a suitable role, OR
        2. Its role_type matches a suitable role, OR
        3. A generic title has at least two role-specific
           signals in the job description.

    Generic skills such as Excel, communication, accounting,
    operations, etc. are not enough by themselves.
    """

    title = normalize_text(
        str(
            job.get(
                "title",
                ""
            )
        )
    )

    role_type = normalize_text(
        str(
            job.get(
                "role_type",
                ""
            )
        )
    )

    description = normalize_text(
        str(
            job.get(
                "description",
                ""
            )
        )
    )

    # ========================================================
    # Strong job-title keywords
    # ========================================================

    role_keywords = {

        # TECH
        "react developer": [
            "react developer",
            "react engineer",
            "react.js developer"
        ],

        "frontend developer": [
            "frontend developer",
            "front end developer",
            "frontend engineer",
            "front-end developer"
        ],

        "full stack developer": [
            "full stack developer",
            "full-stack developer",
            "full stack engineer",
            "full-stack engineer"
        ],

        "backend developer": [
            "backend developer",
            "back end developer",
            "backend engineer",
            "back-end developer"
        ],

        "python developer": [
            "python developer",
            "python engineer",
            "python backend developer"
        ],

        "java developer": [
            "java developer",
            "java engineer",
            "java software developer"
        ],

        "software engineer": [
            "software engineer",
            "software developer",
            "software development engineer",
            "sde"
        ],

        "data analyst": [
            "data analyst",
            "data analytics analyst"
        ],

        "data scientist": [
            "data scientist",
            "data science"
        ],

        "machine learning engineer": [
            "machine learning engineer",
            "ml engineer"
        ],

        "ai engineer": [
            "ai engineer",
            "artificial intelligence engineer"
        ],

        "nlp engineer": [
            "nlp engineer",
            "nlp developer"
        ],

        "devops engineer": [
            "devops engineer",
            "devops"
        ],

        "cloud engineer": [
            "cloud engineer",
            "cloud infrastructure engineer"
        ],

        "cybersecurity analyst": [
            "cybersecurity analyst",
            "cyber security analyst",
            "security analyst",
            "information security analyst"
        ],

        "network engineer": [
            "network engineer",
            "network administrator"
        ],

        "qa/test engineer": [
            "qa engineer",
            "test engineer",
            "quality assurance engineer",
            "software tester"
        ],

        "database developer": [
            "database developer",
            "database engineer",
            "sql developer",
            "database administrator",
            "dba"
        ],

        "ui/ux designer": [
            "ui/ux designer",
            "ui ux designer",
            "ux designer",
            "ui designer",
            "product designer"
        ],

        # BUSINESS
        "business analyst": [
            "business analyst",
            "business analyst intern",
            "business analyst associate",
            "business intelligence analyst"
        ],

        "operations executive": [
            "operations executive",
            "operations associate",
            "operations specialist",
            "operations coordinator",
            "operations analyst",
            "business operations"
        ],

        "business development executive": [
            "business development executive",
            "business development associate",
            "business development specialist",
            "business development representative",
            "bde"
        ],

        "sales executive": [
            "sales executive",
            "sales associate",
            "sales representative",
            "sales specialist"
        ],

        "marketing executive": [
            "marketing executive",
            "marketing associate",
            "marketing specialist",
            "digital marketing executive",
            "digital marketing specialist"
        ],

        "customer success executive": [
            "customer success executive",
            "customer success associate",
            "customer success specialist"
        ],

        "project coordinator": [
            "project coordinator",
            "project coordination",
            "project associate"
        ],

        "project manager": [
            "project manager",
            "program manager"
        ],

        # HR
        "hr executive": [
            "hr executive",
            "human resources executive",
            "hr operations executive",
            "hr associate"
        ],

        "hr intern": [
            "hr intern",
            "human resources intern",
            "hr internship"
        ],

        "talent acquisition": [
            "talent acquisition",
            "talent acquisition specialist",
            "talent acquisition executive",
            "talent acquisition associate"
        ],

        "recruitment specialist": [
            "recruitment specialist",
            "recruitment executive",
            "recruiter",
            "recruitment associate",
            "talent recruiter"
        ],

        "hr generalist": [
            "hr generalist",
            "human resources generalist"
        ],

        "hr coordinator": [
            "hr coordinator",
            "human resources coordinator"
        ],

        # FINANCE
        "accountant": [
            "accountant",
            "staff accountant",
            "junior accountant",
            "senior accountant",
            "accounting executive"
        ],

        "accounts executive": [
            "accounts executive",
            "accounts associate",
            "accounts payable executive",
            "accounts receivable executive"
        ],

        "finance executive": [
            "finance executive",
            "finance associate",
            "finance operations executive"
        ],

        "financial analyst": [
            "financial analyst",
            "finance analyst"
        ],

        "audit associate": [
            "audit associate",
            "audit executive",
            "internal audit",
            "audit analyst",
            "auditor"
        ],

        "banking/finance operations": [
            "banking operations",
            "bank operations",
            "banking associate",
            "finance operations"
        ],

        # OTHER
        "content writer": [
            "content writer",
            "content writing",
            "copywriter",
            "content specialist"
        ],

        "graphic designer": [
            "graphic designer",
            "graphic design",
            "visual designer"
        ],

        "academic counselor": [
            "academic counselor",
            "education counselor",
            "student counselor"
        ],

        "teacher/trainer": [
            "teacher",
            "trainer",
            "training specialist",
            "instructor"
        ],

        "administrative executive": [
            "administrative executive",
            "admin executive",
            "administrative assistant",
            "office administrator"
        ]
    }

    # ========================================================
    # Secondary description signals
    # ========================================================

    secondary_terms = {

        "business analyst": [
            "requirements",
            "requirements gathering",
            "stakeholder",
            "business analysis",
            "process analysis"
        ],

        "operations executive": [
            "operations management",
            "process management",
            "operations",
            "workflow",
            "business operations"
        ],

        "marketing executive": [
            "marketing",
            "digital marketing",
            "social media marketing",
            "campaign management",
            "seo"
        ],

        "hr executive": [
            "human resources",
            "recruitment",
            "talent acquisition",
            "employee relations",
            "hr operations"
        ],

        "hr intern": [
            "human resources",
            "recruitment",
            "talent acquisition",
            "hr operations"
        ],

        "talent acquisition": [
            "talent acquisition",
            "recruitment",
            "candidate sourcing",
            "candidate screening",
            "interviewing"
        ],

        "recruitment specialist": [
            "recruitment",
            "candidate sourcing",
            "candidate screening",
            "talent acquisition",
            "interviewing"
        ],

        "hr generalist": [
            "human resources",
            "employee relations",
            "hr operations",
            "payroll",
            "recruitment"
        ],

        "hr coordinator": [
            "human resources",
            "hr operations",
            "recruitment",
            "onboarding"
        ],

        "accountant": [
            "accounting",
            "bookkeeping",
            "accounts payable",
            "accounts receivable",
            "bank reconciliation"
        ],

        "accounts executive": [
            "accounting",
            "accounts payable",
            "accounts receivable",
            "invoicing",
            "gst"
        ],

        "finance executive": [
            "finance",
            "financial reporting",
            "budgeting",
            "accounting"
        ],

        "financial analyst": [
            "financial analysis",
            "financial modeling",
            "forecasting",
            "investment analysis"
        ],

        "audit associate": [
            "audit",
            "auditing",
            "internal audit",
            "compliance",
            "taxation"
        ],

        "data analyst": [
            "data analyst",
            "data analysis",
            "business analytics",
            "reporting analyst"
        ],

        "data scientist": [
            "data science",
            "machine learning",
            "statistical modeling",
            "data scientist"
        ],

        "content writer": [
            "content writing",
            "copywriting",
            "content creation",
            "editorial"
        ],

        "graphic designer": [
            "graphic design",
            "visual design",
            "creative design",
            "branding"
        ]
    }

    best_score = 0

    # ========================================================
    # Check every suitable candidate role
    # ========================================================

    for role in suitable_roles:

        role_name = normalize_text(
            role.get(
                "role",
                ""
            )
        )

        if not role_name:
            continue

        keywords = role_keywords.get(
            role_name,
            [role_name]
        )

        # ----------------------------------------------------
        # Special protection:
        # Chartered Accountant is a specialized title.
        # Do not treat it as an ordinary Accountant opening.
        # ----------------------------------------------------

        if (
            role_name == "accountant"
            and "chartered accountant" in title
        ):
            continue

        # ----------------------------------------------------
        # Strong title match
        # ----------------------------------------------------

        title_match = any(
            keyword in title
            for keyword in keywords
        )

        if title_match:

            best_score = max(
                best_score,
                100
            )

            continue

        # ----------------------------------------------------
        # Role type match
        # ----------------------------------------------------

        role_type_match = any(
            keyword in role_type
            for keyword in keywords
        )

        if role_type_match:

            best_score = max(
                best_score,
                85
            )

            continue

        # ----------------------------------------------------
        # Generic job title:
        # require at least TWO meaningful signals.
        # ----------------------------------------------------

        secondary = secondary_terms.get(
            role_name,
            []
        )

        secondary_hits = sum(
            1
            for term in secondary
            if term in description
        )

        if secondary_hits >= 2:

            best_score = max(
                best_score,
                65
            )

    # ========================================================
    # Reject weak matches
    # ========================================================

    if best_score < 65:

        return 0

    # ========================================================
    # Existing role bonus scale
    # ========================================================

    return min(
        best_score * 0.15,
        15
    )


# ============================================================
# RECOMMEND JOBS
# ============================================================

def recommend_jobs(
    resume_text,
    sentence_model=None,
    location=None,
    work_type=None
):

    # ========================================================
    # Extract candidate skills
    # ========================================================

    resume_skills = set(
        extract_resume_skills(
            resume_text
        )
    )

    # ========================================================
    # Determine suitable roles
    # ========================================================

    suitable_roles = determine_suitable_roles(
        resume_text
    )

    # ========================================================
    # No roles detected
    # ========================================================

    if not suitable_roles:

        return {

            "resume_skills": sorted(
                resume_skills
            ),

            "suitable_roles": [],

            "jobs": [],

            "location": location,

            "work_type": work_type
        }

    # ========================================================
    # FETCH JOBS
    # ========================================================

    jobs = search_jobs_for_roles(
        suitable_roles,
        location=location,
        work_type=work_type
    )

    recommended = []

    # ========================================================
    # PROCESS EVERY JOB
    # ========================================================

    for job in jobs:

        # ----------------------------------------------------
        # Combine available job information
        # ----------------------------------------------------

        job_text = " ".join([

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
        ])

        # ----------------------------------------------------
        # Resume ↔ Job matching
        # ----------------------------------------------------

        match = calculate_job_match(
            resume_text,
            job_text,
            resume_skills
        )

        # ----------------------------------------------------
        # Role alignment
        # ----------------------------------------------------

        role_bonus = role_match_score(
            job,
            suitable_roles
        )

        # ----------------------------------------------------
        # IMPORTANT:
        #
        # Do NOT show a job merely because it shares a generic
        # skill with the resume.
        #
        # Example:
        #
        # HR resume + Excel
        # should NOT produce:
        # Software Engineer
        #
        # Accountant resume + accounting
        # should NOT automatically produce:
        # Chartered Accountant
        # ----------------------------------------------------

        # Keep the role signal strict for weak matches, but allow a
        # strong semantic Resume↔Job match through when the employer
        # uses unusual title wording (for example SDE vs Software Engineer).
        if role_bonus <= 0 and match["match_score"] < 55:
            continue

        # Keep genuinely relevant jobs even when the raw
        # skill/text score is below 40%. Role alignment is
        # included in the final ResumePulse match score.
        resume_job_match = min(
            match["match_score"] + role_bonus,
            100
        )

        # Do not fill the results page with weak matches.
        # Only show jobs with a meaningful ResumePulse match.
        if resume_job_match < 55:
            continue

        # ----------------------------------------------------
        # Location bonus
        #
        # Actual location filtering remains in job_api.py.
        # ----------------------------------------------------

        location_bonus = 5 if job.get(
            "location_match",
            False
        ) else 0

        # ----------------------------------------------------
        # Final ranking score
        # ----------------------------------------------------

        ranking_score = min(

            resume_job_match

            + location_bonus,

            100
        )

        # ----------------------------------------------------
        # Preserve original job data
        # ----------------------------------------------------

        result = dict(
            job
        )

        # ----------------------------------------------------
        # Add ResumePulse matching information
        # ----------------------------------------------------

        result.update({

            "match_score":
                round(
                    resume_job_match,
                    1
                ),

            "ranking_score":
                round(
                    ranking_score,
                    1
                ),

            "skill_score":
                match["skill_score"],

            "text_score":
                match["text_score"],

            "matched_skills":
                match["matched_skills"],

            "missing_skills":
                match["missing_skills"],

            "job_skills":
                match["job_skills"],

            "role_bonus":
                round(
                    role_bonus,
                    1
                )
        })

        # Keep the application destination available to the HTML card.
        if not result.get("apply_url") and result.get("application_url"):
            result["apply_url"] = result.get("application_url")

        if not result.get("button_text") and result.get("application_label"):
            result["button_text"] = result.get("application_label")

        recommended.append(
            result
        )

    # ========================================================
    # APPLICATION LINK PRIORITY
    #
    # External application
    #       ↓
    # LinkedIn Job
    #       ↓
    # LinkedIn Post
    # ========================================================

    # Only show fresh jobs with a genuine direct employer/ATS
    # application destination. LinkedIn posts, community/social links,
    # and generic non-application URLs stay out of the final cards.
    recommended = [
        job for job in recommended
        if (
            not isinstance(job.get("posted_days"), (int, float))
            or job.get("posted_days") <= 30
        )
        and job.get("apply_url")
        and job.get("apply_url") != "#"
        and (
            int(job.get("application_rank", 0) or 0) >= 5
            or str(job.get("application_type", "")).lower() == "hopin"
        )
    ]

    recommended.sort(

        key=lambda x: (

            1 if x.get("exact_city_match", False) else 0,
            1 if x.get("remote_match", False) else 0,
            x.get("match_score", 0),
            x.get("application_rank", 0),
            -(x.get("posted_days") if isinstance(x.get("posted_days"), (int, float)) else 9999)
        ),

        reverse=True
    )

    # ========================================================
    # DEDUPLICATE JOBS
    # ========================================================

    final_jobs = []

    seen = set()

    for job in recommended:

        # ----------------------------------------------------
        # Prefer API job ID
        # ----------------------------------------------------

        key = job.get(
            "id"
        )

        # ----------------------------------------------------
        # Fallback duplicate key
        # ----------------------------------------------------

        if not key:

            key = (

                str(
                    job.get(
                        "title",
                        ""
                    )
                )

                + "|"

                + str(
                    job.get(
                        "company",
                        ""
                    )
                )

                + "|"

                + str(
                    job.get(
                        "location",
                        ""
                    )
                )
            )

        # ----------------------------------------------------
        # Skip duplicate
        # ----------------------------------------------------

        if key in seen:

            continue

        seen.add(
            key
        )

        final_jobs.append(
            job
        )

        # ----------------------------------------------------
        # Maximum 15 recommendations
        # ----------------------------------------------------

        if len(final_jobs) >= 50:

            break

    # ========================================================
    # RETURN RESULT
    # ========================================================

    return {

        "resume_skills":
            sorted(
                resume_skills
            ),

        "suitable_roles":
            suitable_roles,

        "jobs":
            final_jobs,

        "location":
            location,

        "work_type":
            work_type
    }