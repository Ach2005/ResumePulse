import re
import string
import joblib
import torch
from nltk.corpus import stopwords

stop_words = set(stopwords.words("english"))

classifier = joblib.load("resume_classifier.joblib")
tokenizer = joblib.load("bert_tokenizer.joblib")
bert_model = joblib.load("bert_model.joblib")
bert_model.eval()


def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'\n', ' ', text)
    text = re.sub(r'\r', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    text = text.translate(
        str.maketrans('', '', string.punctuation)
    )
    text = ' '.join(
        word for word in text.split()
        if word not in stop_words
    )
    return text


def predict(text):
    text = clean_text(text)

    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=256,
        padding="max_length"
    )

    with torch.no_grad():
        output = bert_model(**inputs)

    embedding = output.last_hidden_state[:, 0, :].numpy()

    probabilities = classifier.predict_proba(embedding)[0]
    classes = classifier.classes_

    top = probabilities.argsort()[::-1][:5]

    for i in top:
        print(f"{classes[i]:25s} {probabilities[i] * 100:.2f}%")

    print("Prediction:", classifier.predict(embedding)[0])


about_skills = """
IT undergraduate focusing on full-stack development.
Skilled in React, JavaScript, DSA, SQL and software engineering.

Languages: C++, JavaScript, HTML, CSS
Development Tools: React, MySQL, Git, GitHub, Power BI, Excel
Core Skills: DSA, Machine Learning, Web Development, AWS, OOPS, DBMS
"""

projects = """
ResumePulse AI Resume Analysis Platform
Python, Flask, BERT, NLP, Scikit-learn, NumPy.

CakeUp AI-Powered Cake Marketplace Platform
React.js, Node.js, MongoDB, Tailwind CSS.

Developed a full-stack multi-vendor marketplace with product search,
authentication, order tracking, vendor dashboards and admin dashboards.

Personalized Notes Segregator
Python, Flask, HTML, CSS, SQLite.
"""

full_resume = about_skills + projects


print("\n" + "=" * 60)
print("ABOUT + SKILLS")
print("=" * 60)
predict(about_skills)

print("\n" + "=" * 60)
print("PROJECTS")
print("=" * 60)
predict(projects)

print("\n" + "=" * 60)
print("FULL RESUME")
print("=" * 60)
predict(full_resume)
