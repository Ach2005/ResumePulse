import os
import re
import string
from collections import Counter

import joblib
import numpy as np
from flask import Blueprint, render_template, request, current_app
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import spacy
import torch
from nltk.corpus import stopwords

from utils import extract_resume_text
from job_recommendations import determine_suitable_roles, recommend_jobs


candidate_bp = Blueprint("candidate", __name__)


# ============================================================
# MODEL LOADING
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sentence_model = SentenceTransformer("all-MiniLM-L6-v2")

try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None


classifier = None
bert_tokenizer = None
bert_model = None

try:
    classifier = joblib.load(
        os.path.join(BASE_DIR, "resume_classifier.joblib")
    )
except Exception as e:
    print(f"Classifier loading error: {e}")

try:
    bert_tokenizer = joblib.load(
        os.path.join(BASE_DIR, "bert_tokenizer.joblib")
    )
except Exception as e:
    print(f"BERT tokenizer loading error: {e}")

try:
    bert_model = joblib.load(
        os.path.join(BASE_DIR, "bert_model.joblib")
    )
except Exception as e:
    print(f"BERT model loading error: {e}")


# ============================================================
# TEXT CLEANING
# ============================================================

def clean_text(text):
    if not text:
        return ""

    text = str(text)

    # Common OCR corrections
    replacements = {
        "scikit4learn": "scikit-learn",
        "scikit learn": "scikit-learn",
        "react,js": "react.js",
        "react js": "react.js",
        "node js": "node.js",
        "nodejs": "node.js",
        "restful api": "rest api",
        "restful apis": "rest api",
        "javascript": "javascript",
        "java script": "javascript",
        "github": "github",
        "git hub": "github",
        "mongodb": "mongodb",
        "mongo db": "mongodb",
        "mysql": "mysql",
        "power bi": "power bi",
        "machine learning": "machine learning",
        "artificial intelligence": "artificial intelligence",
    }

    text = text.lower()

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ============================================================
# BERT EMBEDDING
# ============================================================

def get_bert_embedding(text):
    if not text or bert_tokenizer is None or bert_model is None:
        return None

    try:
        encoded = bert_tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            padding=True,
            max_length=512
        )

        with torch.no_grad():
            output = bert_model(**encoded)

        embedding = output.last_hidden_state.mean(dim=1).numpy()

        return embedding

    except Exception as e:
        print(f"BERT embedding error: {e}")
        return None


# ============================================================
# ML CLASSIFICATION
# ============================================================

def classify_resume(text):
    """
    ML classifier is used only as a supporting signal.
    It is NOT used as the displayed resume role.
    """

    if not text or classifier is None:
        return None

    try:
        embedding = get_bert_embedding(text)

        if embedding is None:
            return None

        prediction = classifier.predict(embedding)[0]

        result = {
            "category": str(prediction),
            "confidence": None
        }

        if hasattr(classifier, "predict_proba"):
            probabilities = classifier.predict_proba(embedding)[0]
            result["confidence"] = round(
                float(np.max(probabilities)) * 100,
                2
            )

        return result

    except Exception as e:
        print(f"Resume classification error: {e}")
        return None


# ============================================================
# JOB DESCRIPTION ANALYSIS
# ============================================================

def analyze_job_description(job_description):
    if not job_description:
        return None

    roles = determine_suitable_roles(job_description)

    if roles:
        best_role = roles[0]["role"]

        return {
            "category": best_role,
            "confidence": roles[0]["score"],
            "roles": roles
        }

    return {
        "category": "General Software Role",
        "confidence": 0,
        "roles": []
    }


# ============================================================
# CATEGORY MATCH
# ============================================================

def calculate_category_match(job_analysis, resume_classification):
    if not job_analysis or not resume_classification:
        return 0

    job_category = str(
        job_analysis.get("category", "")
    ).lower()

    resume_category = str(
        resume_classification.get("category", "")
    ).lower()

    if not job_category or not resume_category:
        return 0

    if job_category == resume_category:
        return 100

    return 0


# ============================================================
# TECHNICAL SKILLS
# ============================================================

TECHNICAL_SKILLS = [
    "python",
    "java",
    "c++",
    "javascript",
    "typescript",
    "html",
    "css",
    "react",
    "angular",
    "node.js",
    "flask",
    "django",
    "sql",
    "mysql",
    "mongodb",
    "postgresql",
    "sqlite",
    "rest api",
    "git",
    "github",
    "docker",
    "aws",
    "azure",
    "machine learning",
    "deep learning",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "nlp",
    "bert",
    "tailwind",
    "power bi",
    "excel",
    "data analysis",
    "firebase",
    "jwt",
    "redis",
    "oop",
    "oops",
    "dbms",
    "data structures",
    "algorithms"
]


def extract_technical_skills(text):
    text = clean_text(text)

    found = []

    for skill in TECHNICAL_SKILLS:

        if skill in ["c++"]:
            pattern = r"(?<![a-z0-9])c\+\+(?![a-z0-9])"
        else:
            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(skill)
                + r"(?![a-z0-9])"
            )

        if re.search(pattern, text):
            found.append(skill)

    return sorted(set(found))


# ============================================================
# SEMANTIC SIMILARITY
# ============================================================

def calculate_semantic_similarity(job_description, resume_text):

    if not job_description or not resume_text:
        return 0

    try:
        embeddings = sentence_model.encode(
            [job_description, resume_text],
            normalize_embeddings=True
        )

        similarity = cosine_similarity(
            [embeddings[0]],
            [embeddings[1]]
        )[0][0]

        score = float(similarity) * 100

        return round(max(0, min(100, score)), 1)

    except Exception as e:
        print(f"Semantic similarity error: {e}")
        return 0


# ============================================================
# TECHNICAL SKILL MATCH
# ============================================================

def calculate_keyword_similarity(job_description, resume_text):

    job_skills = set(
        extract_technical_skills(job_description)
    )

    resume_skills = set(
        extract_technical_skills(resume_text)
    )

    if not job_skills:
        return 0

    matched = resume_skills.intersection(job_skills)

    score = (
        len(matched) /
        len(job_skills)
    ) * 100

    return round(score, 1)


# ============================================================
# ADVANCED RESUME ANALYSIS
# ============================================================

def advanced_resume_analysis(
    job_description,
    resume_text,
    filename
):

    job_analysis = analyze_job_description(job_description)

    # ML classification is retained as an internal supporting signal.
    resume_classification = classify_resume(resume_text)

    semantic_score = calculate_semantic_similarity(
        job_description,
        resume_text
    )

    technical_score = calculate_keyword_similarity(
        job_description,
        resume_text
    )

    resume_skills = set(
        extract_technical_skills(resume_text)
    )

    job_skills = set(
        extract_technical_skills(job_description)
    )

    matched_skills = sorted(
        resume_skills.intersection(job_skills)
    )

    missing_skills = sorted(
        job_skills - resume_skills
    )

    # Evidence-based roles from actual resume skills
    suitable_roles = determine_suitable_roles(
        resume_text
    )

    # Use the first suitable role as the displayed best role.
    if suitable_roles:
        best_role = suitable_roles[0]["role"]
    else:
        best_role = "Role not determined"

    # Category match is now based on evidence-based role detection,
    # not the unreliable classifier label.
    category_match_score = 0

    if job_analysis and suitable_roles:

        job_category = job_analysis.get(
            "category",
            ""
        ).lower()

        for role in suitable_roles:

            if role["role"].lower() == job_category:
                category_match_score = role["score"]
                break

    # Main score
    final_score = (
        semantic_score * 0.50
        + technical_score * 0.40
        + category_match_score * 0.10
    )

    final_score = round(
        max(0, min(100, final_score)),
        1
    )

    return {
        "filename": filename,

        "final_score": final_score,

        "semantic_score": semantic_score,

        "keyword_score": technical_score,

        "technical_score": technical_score,

        "category_match_score": round(
            category_match_score,
            1
        ),

        "job_analysis": job_analysis,

        # Kept internally for reference.
        # It will NOT be displayed as "Your Resume Category".
        "resume_classification": resume_classification,

        "best_role": best_role,

        "suitable_roles": suitable_roles,

        "resume_skills": sorted(resume_skills),

        "job_skills": sorted(job_skills),

        "matched_skills": matched_skills,

        "missing_skills": missing_skills,

        "model_used": resume_classification is not None,

        "text_preview":
            resume_text[:200] + "..."
            if len(resume_text) > 200
            else resume_text
    }


# ============================================================
# IMPROVEMENT SUGGESTIONS
# ============================================================

def generate_resume_suggestions(
    resume_text,
    job_description,
    analysis
):

    suggestions = []

    matched = analysis.get(
        "matched_skills",
        []
    )

    missing = analysis.get(
        "missing_skills",
        []
    )

    technical_score = analysis.get(
        "technical_score",
        0
    )

    semantic_score = analysis.get(
        "semantic_score",
        0
    )

    # Strong technical alignment
    if technical_score >= 75:

        suggestions.append({
            "title": "Strong technical alignment",
            "description":
                "Your resume matches these job skills: "
                + ", ".join(matched)
                + "."
        })

    elif missing:

        suggestions.append({
            "title": "Add missing technical skills",
            "description":
                "Consider gaining or highlighting relevant "
                "skills such as: "
                + ", ".join(missing)
                + "."
        })

    # Semantic improvement
    if semantic_score < 60:

        suggestions.append({
            "title": "Improve job-specific wording",
            "description":
                "Your technical skills match the job, but the "
                "overall wording of your resume could be closer "
                "to the responsibilities and terminology in the "
                "job description."
        })

    # Missing skills
    if missing and technical_score >= 75:

        suggestions.append({
            "title": "Consider adding relevant skills",
            "description":
                "The job description also mentions: "
                + ", ".join(missing)
                + ". Add these only if you actually have "
                "experience with them."
        })

    # Project impact
    if "project" in resume_text.lower():

        suggestions.append({
            "title": "Add measurable project impact",
            "description":
                "Where possible, include numbers such as "
                "users, accuracy, performance improvement, "
                "processing time, or other measurable results."
        })

    return suggestions


# ============================================================
# CANDIDATE ANALYSIS ROUTE
# ============================================================

@candidate_bp.route(
    "/candidate",
    methods=["GET", "POST"]
)
def candidate():

    if request.method == "GET":
        return render_template(
            "candidate_dashboard.html"
        )

    try:

        resume_file = request.files.get(
            "resume"
        )

        job_description = request.form.get(
            "job_description",
            ""
        ).strip()

        if not resume_file:

            return render_template(
                "candidate_dashboard.html",
                error="Please upload your resume."
            )

        if not resume_file.filename:

            return render_template(
                "candidate_dashboard.html",
                error="Invalid resume file."
            )

        if not job_description:

            return render_template(
                "candidate_dashboard.html",
                error="Please enter a job description."
            )

        upload_folder = current_app.config.get(
            "UPLOAD_FOLDER",
            "uploads"
        )

        os.makedirs(
            upload_folder,
            exist_ok=True
        )

        filename = resume_file.filename

        file_path = os.path.join(
            upload_folder,
            filename
        )

        resume_file.save(file_path)

        resume_text = extract_resume_text(
            file_path
        )

        if (
            not resume_text
            or len(resume_text.strip()) < 30
        ):

            return render_template(
                "candidate_dashboard.html",
                error=
                    "Could not extract enough text "
                    "from the resume."
            )

        analysis = advanced_resume_analysis(
            job_description,
            resume_text,
            filename
        )

        suggestions = generate_resume_suggestions(
            resume_text,
            job_description,
            analysis
        )

        return render_template(
            "candidate_results.html",

            analysis=analysis,

            suggestions=suggestions,

            resume_text=resume_text,

            filename=filename
        )

    except Exception as e:

        print(
            f"Candidate analysis error: {e}"
        )

        return render_template(
            "candidate_dashboard.html",
            error=
                "Something went wrong while "
                "analyzing the resume."
        )


# ============================================================
# JOB RECOMMENDATION ROUTE
# ============================================================

@candidate_bp.route(
    "/candidate/jobs",
    methods=["GET", "POST"]
)
def candidate_jobs():

    # ========================================================
    # STEP 1:
    # SHOW RESUME + LOCATION FORM
    # ========================================================

    if request.method == "GET":

        return render_template(
            "job_search.html"
        )


    # ========================================================
    # STEP 2:
    # PROCESS FORM
    # ========================================================

    try:

        resume_file = request.files.get(
            "resume"
        )

        location = request.form.get(
            "location",
            ""
        ).strip()


        # ====================================================
        # VALIDATION
        # ====================================================

        if not resume_file:

            return render_template(
                "job_search.html",
                error="Please upload your resume.",
                location=location
            )


        if not resume_file.filename:

            return render_template(
                "job_search.html",
                error="Invalid resume file.",
                location=location
            )


        if not location:

            return render_template(
                "job_search.html",
                error="Please enter your preferred location."
            )


        # ====================================================
        # SAVE RESUME
        # ====================================================

        upload_folder = current_app.config.get(
            "UPLOAD_FOLDER",
            "uploads"
        )

        os.makedirs(
            upload_folder,
            exist_ok=True
        )


        filename = resume_file.filename

        file_path = os.path.join(
            upload_folder,
            filename
        )


        resume_file.save(
            file_path
        )


        # ====================================================
        # EXTRACT RESUME TEXT
        # ====================================================

        resume_text = extract_resume_text(
            file_path
        )


        if (
            not resume_text
            or len(
                resume_text.strip()
            ) < 30
        ):

            return render_template(
                "job_search.html",
                error=
                    "Could not extract enough text "
                    "from the resume. Please upload "
                    "a readable PDF or Word document.",
                location=location
            )


        # ====================================================
        # GET JOB RECOMMENDATIONS
        # ====================================================

        results = recommend_jobs(
            resume_text,
            sentence_model,
            location
        )


        # ====================================================
        # SHOW RESULTS ON SEPARATE PAGE
        # ====================================================

        return render_template(
            "job_recommendations.html",
            results=results
        )


    except Exception as e:

        print(
            f"Job recommendation error: {e}"
        )

        return render_template(
            "job_search.html",
            error=
                "Something went wrong while "
                "finding jobs. Please try again."
        )