
# ResumePulse – AI-Powered Resume Analysis & Job Recommendation Platform

ResumePulse is an AI-powered resume analysis and job recommendation platform that helps candidates analyse their resumes, identify suitable job roles, discover relevant job opportunities, and understand their skill gaps. It also provides recruiters with tools to analyse and evaluate candidate resumes.

---

## 🚀 Features

### 👨‍💻 Candidate Mode

- **Resume Parsing:** Upload and extract information from PDF and DOCX resumes.
- **AI Resume Analysis:** Analyse resume content using NLP and machine learning.
- **Skill Extraction:** Identify technical skills and relevant competencies.
- **Job Role Prediction:** Predict suitable job categories based on resume content.
- **Job Recommendations:** Discover relevant job opportunities based on resume-job matching.
- **Skill Gap Analysis:** Identify matched and missing skills for job opportunities.
- **Semantic Matching:** Calculate relevance using semantic similarity and technical skill matching.
- **Job Information:** View salary details, locations, and direct application links.

### 🏢 Recruiter Mode

- Analyse and evaluate candidate resumes.
- Extract relevant candidate skills and information.
- Support resume screening and candidate evaluation.
- Compare candidate profiles against job requirements.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Frontend | HTML, CSS, JavaScript |
| Machine Learning | Scikit-learn, Logistic Regression |
| NLP & AI | BERT, Sentence Transformers |
| Data Processing | Pandas, NumPy |
| Resume Processing | PDF and DOCX extraction |
| External Integration | Job APIs |

---

## 📂 Project Structure

```text
ResumePulse/
│
├── app.py
├── candidate.py
├── recruiter.py
├── utils.py
├── job_api.py
├── job_recommendations.py
│
├── scripts/
│   └── train_model.py
│
├── tests/
│
├── templates/
├── static/
│
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/ResumePulse.git
cd ResumePulse
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Machine Learning Models

The trained BERT model is not included in this repository due to its large file size.

The application requires the following model files:

- `bert_model.joblib`
- `bert_tokenizer.joblib`
- `resume_classifier.joblib`

Obtain the required model artifacts separately and place them in the project root directory before running the application.

### 6. Run the Application

```bash
python app.py
```

Open your browser and navigate to:

```text
http://127.0.0.1:5000/
```

---

## 🧠 Model Training

The model training script is available in:

```text
scripts/train_model.py
```

The training pipeline:

1. Loads and preprocesses resume datasets.
2. Cleans resume text using NLP preprocessing.
3. Generates contextual embeddings using BERT.
4. Splits the dataset into training and testing sets.
5. Trains a Logistic Regression classifier.
6. Evaluates the model using accuracy and classification metrics.
7. Saves the trained classifier and BERT components.

**Note:** Training datasets are not included in this repository because they contain resume information and personal data.

---

## 🔮 Future Improvements

- Improve resume-job matching accuracy.
- Expand external job API integrations.
- Enhance recruiter-side candidate filtering.
- Improve model deployment and inference performance.
- Introduce additional AI-powered career recommendations.

---

## ⚠️ Disclaimer

ResumePulse is developed for educational and practical software development purposes. Resume analysis and job recommendations are intended to assist users and should not be considered guaranteed hiring outcomes.

---
