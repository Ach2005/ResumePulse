from flask import Blueprint, render_template, request, current_app
import os
import joblib
import numpy as np
import re
import string
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import torch
from nltk.corpus import stopwords
from utils import extract_resume_text
import spacy

recruiter_bp = Blueprint('recruiter', __name__)

# ============================================================
# LOAD MODELS
# ============================================================

try:
    sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
    print("Sentence Transformer loaded successfully!")

    nlp = spacy.load("en_core_web_sm")
    print("spaCy model loaded successfully!")

    try:
        clf = joblib.load('resume_classifier.joblib')
        bert_tokenizer = joblib.load('bert_tokenizer.joblib')
        bert_model = joblib.load('bert_model.joblib')

        print("Resume classifier loaded successfully!")
        print("BERT model and tokenizer loaded successfully!")

    except Exception as e:
        print(f"Error loading trained models: {e}")
        clf = None
        bert_tokenizer = None
        bert_model = None

except Exception as e:
    print(f"Error loading models: {e}")
    sentence_model = None
    nlp = None
    clf = None
    bert_tokenizer = None
    bert_model = None


# ============================================================
# TEXT CLEANING
# ============================================================

def clean_text(text):

    text = str(text)
    text = text.lower()

    corrections = {
        "scikit4earn": "scikit-learn",
        "scikit learn": "scikit-learn",
        "react,js": "react.js",
        "react js": "react.js",
        "node js": "node.js",
        "al-powered": "ai-powered",
        "al powered": "ai-powered",
        "$3": "s3",
        "centficate": "certificate",
        "fullstack": "full-stack",
        "webbased": "web-based",
        "realtime": "real-time"
    }

    for wrong, correct in corrections.items():
        text = text.replace(wrong, correct)

    text = re.sub(r'\n', ' ', text)
    text = re.sub(r'\r', ' ', text)
    text = re.sub(r'\s+', ' ', text)

    text = text.translate(
        str.maketrans('', '', string.punctuation)
    )

    stop_words = set(stopwords.words('english'))

    text = ' '.join(
        word for word in text.split()
        if word not in stop_words
    )

    return text


# ============================================================
# BERT
# ============================================================

def get_bert_embedding(text):

    if bert_model is None or bert_tokenizer is None:
        return None

    try:

        inputs = bert_tokenizer(
            text,
            return_tensors='pt',
            truncation=True,
            max_length=256,
            padding='max_length'
        )

        with torch.no_grad():
            outputs = bert_model(**inputs)

        return outputs.last_hidden_state[:, 0, :].squeeze().numpy()

    except Exception as e:
        print(f"Error in BERT embedding: {e}")
        return None


# ============================================================
# RESUME CLASSIFICATION
# ============================================================

def classify_resume(resume_text):

    if clf is None:
        return None

    try:

        clean_resume = clean_text(resume_text)

        embedding = get_bert_embedding(clean_resume)

        if embedding is None:
            return None

        embedding = embedding.reshape(1, -1)

        predicted_category = clf.predict(embedding)[0]

        probabilities = clf.predict_proba(embedding)[0]

        confidence = np.max(probabilities) * 100

        category_scores = {
            category: round(prob * 100, 2)
            for category, prob in zip(
                clf.classes_,
                probabilities
            )
        }

        return {
            'predicted_category': predicted_category,
            'confidence': confidence,
            'all_categories': category_scores,
            'embedding_used': True
        }

    except Exception as e:
        print(f"Error in resume classification: {e}")
        return None


# ============================================================
# JOB DESCRIPTION CLASSIFICATION
# ============================================================

def analyze_job_description(job_description):

    if clf is None:
        return None

    try:

        clean_job = clean_text(job_description)

        job_embedding = get_bert_embedding(clean_job)

        if job_embedding is None:
            return None

        job_embedding = job_embedding.reshape(1, -1)

        job_category = clf.predict(job_embedding)[0]

        job_probabilities = clf.predict_proba(job_embedding)[0]

        job_confidence = np.max(job_probabilities) * 100

        return {
            'predicted_category': job_category,
            'confidence': job_confidence,
            'all_probabilities': {
                cat: round(prob * 100, 2)
                for cat, prob in zip(
                    clf.classes_,
                    job_probabilities
                )
            }
        }

    except Exception as e:
        print(f"Error in job description analysis: {e}")
        return None


# ============================================================
# CATEGORY MATCH
# ============================================================

def calculate_category_match(
    job_analysis,
    resume_classification
):

    if not job_analysis or not resume_classification:
        return 0

    job_probs = job_analysis['all_probabilities']
    resume_probs = resume_classification['all_categories']

    common_categories = (
        set(job_probs.keys())
        & set(resume_probs.keys())
    )

    if not common_categories:
        return 0

    max_match = max(
        (job_probs[cat] * resume_probs[cat]) / 100
        for cat in common_categories
    )

    return min(100, max_match)


# ============================================================
# TECHNICAL SKILLS
# ============================================================

TECHNICAL_SKILLS = {
    'python': r'\bpython\b',
    'java': r'\bjava\b',
    'c++': r'\bc\+\+\b',
    'javascript': r'\bjavascript\b',
    'typescript': r'\btypescript\b',
    'html': r'\bhtml5?\b',
    'css': r'\bcss3?\b',
    'react': r'\breact(?:\.js)?\b',
    'angular': r'\bangular\b',
    'node.js': r'\bnode(?:\.js)?\b',
    'flask': r'\bflask\b',
    'django': r'\bdjango\b',
    'rest api': r'\brest(?:ful)?\s*(?:api|apis)\b',
    'sql': r'\bsql\b',
    'mysql': r'\bmysql\b',
    'mongodb': r'\bmongodb\b',
    'postgresql': r'\bpostgres(?:ql)?\b',
    'sqlite': r'\bsqlite\b',
    'git': r'\bgit\b',
    'github': r'\bgithub\b',
    'docker': r'\bdocker\b',
    'aws': r'\baws\b',
    'azure': r'\bazure\b',
    'machine learning': r'\bmachine learning\b',
    'deep learning': r'\bdeep learning\b',
    'nlp': r'\bnlp\b',
    'bert': r'\bbert\b',
    'scikit-learn': r'\bscikit[- ]learn\b',
    'tailwind css': r'\btailwind\s*css\b',
    'jwt': r'\bjwt\b',
    'rbac': r'\brbac\b',
    'ci/cd': r'\bci\s*/\s*cd\b'
}


def extract_technical_skills(text):

    text = str(text).lower()

    found_skills = set()

    for skill, pattern in TECHNICAL_SKILLS.items():

        if re.search(pattern, text):
            found_skills.add(skill)

    return found_skills


def calculate_keyword_similarity(text1, text2):

    job_skills = extract_technical_skills(text1)
    resume_skills = extract_technical_skills(text2)

    if not job_skills:
        return 0.0

    matched_skills = job_skills.intersection(
        resume_skills
    )

    score = (
        len(matched_skills)
        / len(job_skills)
    ) * 100

    return min(100, score)


# ============================================================
# SEMANTIC SIMILARITY
# ============================================================

def calculate_semantic_similarity(text1, text2):

    if sentence_model is None:
        return 0.0

    try:

        embeddings = sentence_model.encode(
            [text1, text2],
            normalize_embeddings=True
        )

        similarity = cosine_similarity(
            [embeddings[0]],
            [embeddings[1]]
        )[0][0]

        return max(
            0,
            min(100, similarity * 100)
        )

    except Exception as e:

        print(
            f"Error in semantic similarity: {e}"
        )

        return 0.0


# ============================================================
# ANALYSIS
# ============================================================

def advanced_resume_analysis(
    job_description,
    resume_text,
    filename
):

    job_analysis = analyze_job_description(
        job_description
    )

    resume_classification = classify_resume(
        resume_text
    )

    clean_job = clean_text(job_description)

    clean_resume = clean_text(resume_text)

    semantic_score = calculate_semantic_similarity(
        clean_job,
        clean_resume
    )

    skill_score = calculate_keyword_similarity(
        clean_job,
        clean_resume
    )

    if job_analysis and resume_classification:

        category_match_score = calculate_category_match(
            job_analysis,
            resume_classification
        )

        final_score = (
            semantic_score * 0.50 +
            skill_score * 0.40 +
            category_match_score * 0.10
        )

        model_used = True

    else:

        final_score = (
            semantic_score * 0.60 +
            skill_score * 0.40
        )

        category_match_score = 0
        model_used = False

    final_score = max(
        0,
        min(100, final_score)
    )

    return {
        'filename': filename,
        'final_score': final_score,
        'model_used': model_used,
        'job_analysis': job_analysis,
        'resume_classification': resume_classification,
        'category_match_score': category_match_score,
        'semantic_score': semantic_score,
        'keyword_score': skill_score,
        'text_preview': (
            resume_text[:200] + "..."
            if len(resume_text) > 200
            else resume_text
        )
    }


# ============================================================
# PROCESS MULTIPLE RESUMES
# ============================================================

def process_resumes(
    job_description,
    resume_texts
):

    results = []

    for resume in resume_texts:

        analysis = advanced_resume_analysis(
            job_description,
            resume['text'],
            resume['filename']
        )

        result_data = {
            "filename": analysis['filename'],
            "similarity": round(
                analysis['final_score'],
                1
            ),
            "text": analysis['text_preview'],
            "semantic_score": round(
                analysis['semantic_score'],
                1
            ),
            "keyword_score": round(
                analysis['keyword_score'],
                1
            ),
            "model_used": analysis['model_used'],
            "category_match_score": round(
                analysis['category_match_score'],
                1
            )
        }

        if analysis['model_used']:

            if analysis['job_analysis']:

                result_data["job_category"] = (
                    analysis[
                        'job_analysis'
                    ]['predicted_category']
                )

                result_data["job_confidence"] = round(
                    analysis[
                        'job_analysis'
                    ]['confidence'],
                    1
                )

            if analysis['resume_classification']:

                result_data["resume_category"] = (
                    analysis[
                        'resume_classification'
                    ]['predicted_category']
                )

                result_data["resume_confidence"] = round(
                    analysis[
                        'resume_classification'
                    ]['confidence'],
                    1
                )

                result_data["all_categories"] = (
                    analysis[
                        'resume_classification'
                    ]['all_categories']
                )

        results.append(result_data)

    results.sort(
        key=lambda x: x['similarity'],
        reverse=True
    )

    return results


# ============================================================
# RECRUITER ROUTE
# ============================================================

@recruiter_bp.route(
    '/recruiter',
    methods=['GET', 'POST']
)
def recruiter_dashboard():

    if request.method == 'POST':

        job_description = request.form[
            'job_description'
        ]

        resume_files = request.files.getlist(
            'resumes'
        )

        resume_texts = []

        for file in resume_files:

            if file.filename:

                filepath = os.path.join(
                    current_app.config[
                        'UPLOAD_FOLDER'
                    ],
                    file.filename
                )

                file.save(filepath)

                text = extract_resume_text(
                    filepath
                )

                resume_texts.append({
                    'filename': file.filename,
                    'text': text
                })

        results = process_resumes(
            job_description,
            resume_texts
        )

        return render_template(
            'results.html',
            results=results,
            job_description=job_description
        )

    return render_template(
        'recruiter_dashboard.html'
    )