import pandas as pd
import numpy as np
import re
import string
import joblib

from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score

from transformers import BertTokenizer, BertModel
import torch
from tqdm import tqdm

import nltk
from nltk.corpus import stopwords

nltk.download('stopwords')


# ============================================================
# 1. Load dataset
# ============================================================

df = pd.read_csv('resumes_experiment_v2.csv')

print(f"Total resumes: {len(df)}")
print(f"Total categories: {df['Category'].nunique()}")

print("\nCategory distribution:")
print(df['Category'].value_counts())


# ============================================================
# 2. Data cleaning
# ============================================================

stop_words = set(stopwords.words('english'))

stop_words = set(stopwords.words('english'))

def clean_text(text):
    text = str(text)
    text = text.lower()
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

df['cleaned_resume'] = df['Resume'].apply(clean_text)


# ============================================================
# 3. Load BERT
# ============================================================

print("\nLoading BERT model...")

tokenizer = BertTokenizer.from_pretrained(
    'bert-base-uncased'
)

bert_model = BertModel.from_pretrained(
    'bert-base-uncased'
)

bert_model.eval()

print("BERT loaded successfully!")


# ============================================================
# 4. Generate BERT embeddings
# ============================================================

def get_bert_embedding(text):

    inputs = tokenizer(
        text,
        return_tensors='pt',
        truncation=True,
        max_length=256,
        padding='max_length'
    )

    with torch.no_grad():

        outputs = bert_model(**inputs)

    # [CLS] token embedding
    embedding = outputs.last_hidden_state[:, 0, :]

    return embedding.squeeze().numpy()


embeddings = []

print("\nCreating BERT embeddings...")

for text in tqdm(
    df['cleaned_resume'],
    desc='Embedding resumes'
):

    try:

        emb = get_bert_embedding(text)

    except Exception as e:

        print(f"\nEmbedding error: {e}")
        emb = np.zeros(768)

    embeddings.append(emb)


embeddings = np.vstack(embeddings)

print(f"\nEmbedding shape: {embeddings.shape}")


# ============================================================
# 5. Prepare training data
# ============================================================

X = embeddings
y = df['Category']


# Stratified split keeps the category distribution balanced
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print(f"\nTraining samples: {len(X_train)}")
print(f"Testing samples: {len(X_test)}")


# ============================================================
# 6. Train Logistic Regression classifier
# ============================================================

print("\nTraining classifier...")

clf = LogisticRegression(
    max_iter=2000,
    class_weight='balanced'
)

clf.fit(X_train, y_train)


# ============================================================
# 7. Evaluate model
# ============================================================

y_pred = clf.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

print("\n" + "=" * 60)
print("MODEL EVALUATION")
print("=" * 60)

print(f"\nAccuracy: {accuracy * 100:.2f}%\n")

print(classification_report(
    y_test,
    y_pred,
    zero_division=0
))


# ============================================================
# 8. Save trained models
# ============================================================

joblib.dump(
    clf,
    'resume_classifier.joblib'
)

joblib.dump(
    tokenizer,
    'bert_tokenizer.joblib'
)

joblib.dump(
    bert_model,
    'bert_model.joblib'
)

print("\n" + "=" * 60)
print("Model and BERT pipeline saved successfully!")
print("=" * 60)