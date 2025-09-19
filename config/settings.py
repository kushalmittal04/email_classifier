import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# API Scopes
SCOPES = {
    'readonly': ['https://www.googleapis.com/auth/gmail.readonly'],
    'modify': ['https://www.googleapis.com/auth/gmail.modify']
}

# File paths
SECURE_DIR = BASE_DIR / 'secure_files'
DATA_DIR = BASE_DIR / 'data'

# Credentials
CREDENTIALS_FILE = SECURE_DIR / 'credentials.json'
READONLY_TOKEN_FILE = SECURE_DIR / 'readonly_token.json'
MODIFY_TOKEN_FILE = SECURE_DIR / 'modify_token.json'

# Classification labels
CLASSIFICATION_LABELS = [
    "Security", "Promotions", "Scholarships", "Placements",
    "Academics", "University", "Tech", "Developer", "Training",
    "Hackathons", "Webinars", "Networking", "Faculty", "Department",
    "Alumni", "Personal", "Spam", "Travel", "Other"
]

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
SECURE_DIR.mkdir(exist_ok=True)

# Processing parameters
MAX_BODY_LENGTH = 50000  # For CSV export
MIN_TEXT_LENGTH = 15     # Minimum text length for reliable classification

# Custom stopwords to preserve (domain-specific terms)
CUSTOM_STOPWORDS = {
    'nic', 'university', 'college', 'department', 'campus',
    'student', 'faculty', 'professor', 'academic'
}