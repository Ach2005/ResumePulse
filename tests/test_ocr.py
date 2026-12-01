import re
import string
import joblib
import torch
from nltk.corpus import stopwords

from utils import extract_resume_text


# --------------------------------------------------
# 1. Extract resume text using the ACTUAL OCR pipeline
# --------------------------------------------------

pdf_path = "dummyresumes/resume_screenshot.pdf"

text = extract_resume_text(pdf_path)

print("\n" + "=" * 60)
print("OCR TEXT LENGTH:", len(text))
print("=" * 60)

print(text[:3000])


# --------------------------------------------------
# 2. Apply the same cleaning used during training
# --------------------------------------------------

stop_words = set(stopwords.words("english"))


def clean_text(text):
    text = str(text)
    text = text.lower()
    text = re.sub(r'\n', ' ', text)
    text = re.sub(r'\r', ' ', text)
    text = re.sub(r'\s+', ' ', text)

    # Same preprocessing used during model training
    text = text.translate(
        str.maketrans('', '', string.punctuation)
    )

    text = ' '.join(
        word for word in text.split()
        if word not in stop_words
    )

    return text


cleaned_text = clean_text(text)

print("\n" + "=" * 60)
print("CLEANED TEXT LENGTH:", len(cleaned_text))
print("=" * 60)

print(cleaned_text[:3000])


# --------------------------------------------------
# 3. Load the CURRENT model
# --------------------------------------------------

print("\nLoading classifier and BERT model...")

classifier = joblib.load("resume_classifier.joblib")
tokenizer = joblib.load("bert_tokenizer.joblib")
bert_model = joblib.load("bert_model.joblib")

bert_model.eval()


# --------------------------------------------------
# 4. Generate BERT embedding
# --------------------------------------------------

inputs = tokenizer(
    cleaned_text,
    return_tensors="pt",
    truncation=True,
    padding="max_length",
    max_length=256
)

with torch.no_grad():
    outputs = bert_model(**inputs)

embedding = outputs.last_hidden_state[:, 0, :].numpy()


# --------------------------------------------------
# 5. Predict category
# --------------------------------------------------

probabilities = classifier.predict_proba(embedding)[0]
classes = classifier.classes_

top_indices = probabilities.argsort()[::-1][:10]

print("\n" + "=" * 60)
print("OCR RESUME CLASSIFICATION")
print("=" * 60)

for index in top_indices:
    print(
        f"{classes[index]:30s} "
        f"{probabilities[index] * 100:.2f}%"
    )

print("=" * 60)

prediction = classifier.predict(embedding)[0]

print(f"\nFINAL PREDICTION: {prediction}")