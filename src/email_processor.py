import pandas as pd
import re
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
from transformers import pipeline
from tqdm import tqdm
import torch
import logging

from config import settings

logger = logging.getLogger(__name__)

class EmailProcessor:
    def __init__(self, custom_stopwords=None):
        # Setup NLTK
        nltk.download("punkt", quiet=True)
        nltk.download("stopwords", quiet=True)
        nltk.download("wordnet", quiet=True)
        
        # Custom stopwords - preserve domain-specific terms
        self.stop_words = set(stopwords.words("english"))
        if custom_stopwords:
            self.stop_words.update(custom_stopwords)
        
        # Remove common words that might be important in emails
        self.stop_words -= {'university', 'college', 'department', 'professor', 'dr', 'mr', 'ms', 
                           'email', 'phone', 'address', 'website', 'web', 'http', 'https', 'www'}
        
        self.lemmatizer = WordNetLemmatizer()
        
        # Use GPU if available
        self.device = 0 if torch.cuda.is_available() else -1
        logger.info(f"Using device: {'GPU' if self.device == 0 else 'CPU'}")
        
        # Initialize classifier
        self.classifier = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli",
            device=self.device
        )

    def preprocess_text(self, text, aggressive=False):
        """Preprocess text for classification with options for different aggression levels"""
        if pd.isnull(text) or not text.strip():
            return ""
            
        text = str(text).lower()
        
        if not aggressive:
            # Less aggressive cleaning - keep some structure
            text = re.sub(r"<.*?>", " ", text)  # remove HTML
            text = re.sub(r"http\S+|www\S+|https\S+", " URL ", text)  # replace URLs with token
            text = re.sub(r"\S+@\S+", " EMAIL ", text)  # replace emails with token
            text = re.sub(r"[^a-zA-Z0-9\s\.\-\!\,\?]", " ", text)  # keep some punctuation
        else:
            # More aggressive cleaning
            text = re.sub(r"<.*?>", " ", text)
            text = re.sub(r"http\S+|www\S+|https\S+", " ", text)
            text = re.sub(r"\S+@\S+", " ", text)
            text = re.sub(r"[^a-zA-Z\s]", " ", text)
        
        text = re.sub(r"\s+", " ", text).strip()
        
        # Skip processing for very short texts to avoid over-cleaning
        if len(text.split()) <= 3:
            return text
            
        tokens = word_tokenize(text)
        tokens = [self.lemmatizer.lemmatize(w) for w in tokens if w not in self.stop_words and len(w) > 2]
        
        # If we end up with nothing, fall back to original (but cleaned)
        if not tokens:
            return text
            
        return " ".join(tokens)

    def process_emails(self, input_file, output_file=None, min_text_length=10):
        """Process and classify emails with quality checks"""
        if output_file is None:
            output_file = f"labeled_{input_file.name}"
        
        # Load Data
        df = pd.read_csv(input_file)
        logger.info(f"Loaded {len(df)} emails from {input_file}")

        # Normalize column names
        df.rename(columns={
            "ID": "id", 
            "Subject": "subject", 
            "Body_Text": "body_text",
            "Body_Text_Full": "body_text_full"
        }, inplace=True)

        # Use full body text if available, otherwise use truncated
        if 'body_text_full' in df.columns and not df['body_text_full'].isna().all():
            body_col = 'body_text_full'
            logger.info("Using full body text for processing")
        else:
            body_col = 'body_text'
            logger.info("Using truncated body text for processing")

        # Apply Preprocessing with progress bar
        tqdm.pandas(desc="Preprocessing subjects")
        df["clean_subject"] = df["subject"].progress_apply(
            lambda x: self.preprocess_text(x, aggressive=False)
        )
        
        tqdm.pandas(desc="Preprocessing bodies")
        df["clean_body"] = df[body_col].progress_apply(
            lambda x: self.preprocess_text(x, aggressive=False)
        )

        # Identify emails with insufficient text
        df["text_length"] = (df["clean_subject"] + " " + df["clean_body"]).str.len()
        short_emails = df[df["text_length"] < min_text_length]
        
        if len(short_emails) > 0:
            logger.warning(f"{len(short_emails)} emails have very short text and may be poorly classified")
            # For very short emails, use more text
            df.loc[df["text_length"] < min_text_length, "clean_body"] = df.loc[
                df["text_length"] < min_text_length, body_col
            ].apply(lambda x: self.preprocess_text(x, aggressive=True))

        # Classify emails in batches
        combined_texts = (df["clean_subject"] + " [SEP] " + df["clean_body"]).tolist()
        results = []
        
        # Filter out empty texts
        valid_indices = [i for i, text in enumerate(combined_texts) if text.strip()]
        valid_texts = [combined_texts[i] for i in valid_indices]
        
        logger.info(f"Classifying {len(valid_texts)} emails with sufficient text")

        batch_size = 8
        for i in tqdm(range(0, len(valid_texts), batch_size), desc="Classifying emails"):
            batch = valid_texts[i:i+batch_size]
            try:
                batch_results = self.classifier(batch, settings.CLASSIFICATION_LABELS, multi_label=False)
                if isinstance(batch_results, dict):  # single input case
                    batch_results = [batch_results]
                results.extend(batch_results)
            except Exception as e:
                logger.error(f"Classification error in batch {i//batch_size}: {str(e)}")
                # Add placeholder results for failed batch
                results.extend([{"labels": ["Other"], "scores": [0.0]}] * len(batch))

        # Store Results
        df["label"] = "Other"  # Default label
        df["confidence"] = 0.0  # Default confidence
        
        for idx, result_idx in enumerate(valid_indices):
            if idx < len(results):
                df.at[result_idx, "label"] = results[idx]["labels"][0]
                df.at[result_idx, "confidence"] = results[idx]["scores"][0]

        # Save Output
        output_path = settings.DATA_DIR / output_file
        df.to_csv(output_path, index=False)

        logger.info(f"Labeled file saved as {output_path}")
        
        # Evaluate performance
        self.evaluate_classifier(df)
        
        return df, output_path

    def evaluate_classifier(self, df):
        """Evaluate classifier performance"""
        print("\n" + "="*50)
        print("CLASSIFIER PERFORMANCE EVALUATION")
        print("="*50)
        
        print("\nLabel Distribution:")
        print(df['label'].value_counts())
        
        print(f"\nAverage Confidence: {df['confidence'].mean():.3f}")
        print(f"Median Confidence: {df['confidence'].median():.3f}")
        
        # Check low-confidence predictions
        low_confidence = df[df['confidence'] < 0.7]
        print(f"\nLow confidence predictions (<0.7): {len(low_confidence)}")
        if len(low_confidence) > 0:
            print("Low confidence labels:")
            print(low_confidence['label'].value_counts())
        
        # Check very short emails
        short_emails = df[df['text_length'] < 20]
        print(f"\nVery short emails (<20 chars): {len(short_emails)}")
        if len(short_emails) > 0:
            print("Short email labels:")
            print(short_emails['label'].value_counts())
        
        print("\nConfidence by label:")
        for label in df['label'].unique():
            label_data = df[df['label'] == label]
            print(f"{label}: {label_data['confidence'].mean():.3f} "
                  f"(n={len(label_data)})")
        
        print("="*50)