# 📧 Gmail Email Classifier

## 📌 Project Overview

The **Gmail Email Classifier** is a Python-based automation tool that **fetches emails from Gmail**, classifies them using **zero-shot learning with HuggingFace Transformers**, and optionally applies labels directly to your Gmail inbox.  

It demonstrates the integration of **Google Gmail API** with **NLP models** to organize emails intelligently.

The system includes:
- Gmail API integration with OAuth2.0 authentication.
- Zero-shot text classification for categorizing emails.
- Option to apply labels back to Gmail automatically.
- Export of results into CSV format for further analysis.

---

## 🔧 Tech Stack

- **Python 3.10+**
- **Google Gmail API** (via `google-api-python-client`)
- **HuggingFace Transformers** (for zero-shot classification)
- **PyTorch** (backend for HuggingFace models)
- **pandas** (data processing & CSV export)
- **NLTK** (text preprocessing)
- **tqdm** (progress visualization)
- **dotenv** (environment management)

---

## 🚀 Features & Implementation

### 1. 📥 Email Fetching
- Fetches emails from Gmail using **Gmail API**.
- Supports filtering by **date range**.
- Downloads **subject, sender, snippet, and body**.

### 2. 🤖 Email Classification
- Applies **zero-shot classification** to categorize emails without training.
- Example categories: Work, Finance, Promotions, Social, Spam.
- Uses HuggingFace pre-trained models.

### 3. 🏷️ Gmail Labeling
- Creates Gmail labels automatically (if not present).
- Applies predicted labels to corresponding emails.
- Gives the option to skip labeling and just export results.

### 4. 📊 Data Export
- Saves fetched and classified emails into **CSV files**.
- CSV includes subject, sender, body, predicted label, and confidence score.

---

## 📱 Workflow

1. **Authenticate** → OAuth2.0 login with Gmail account.  
2. **Fetch** → Retrieve emails for a given date range.  
3. **Classify** → Run HuggingFace zero-shot classifier on emails.  
4. **Apply Labels** → Optionally apply results back to Gmail inbox.  
5. **Export** → Store results in `/data` as CSV.  

---

## ✅ Best Practices Followed
- Secure handling of Gmail credentials (`secure_files/credentials.json` not committed to version control).
- Modular project structure (`src/`, `config/`, `data/`).
- Environment isolation using `requirements.txt`.
- Progress tracking with **tqdm**.
- Zero-shot approach → No need for custom dataset or fine-tuning.

---

## Setup

1. Clone or download this project
2. Install dependencies:

```
pip install -r requirements.txt
```

3. Set up Google OAuth credentials:
- Go to the [Google Cloud Console](https://console.cloud.google.com/)
- Create a new project or select an existing one
- Enable the Gmail API
- Create OAuth 2.0 credentials (Desktop application type)
- Download the credentials JSON file and save it as `secure_files/credentials.json`

## Usage

Run the main script:

```
python -m src.main
```


Follow the prompts to:
1. Enter the date range for emails to process
2. Wait for emails to be fetched and classified
3. Choose whether to apply the labels to your Gmail

---

## Project Structure

- `src/`: Source code modules
- `config/`: Configuration settings
- `secure_files/`: Authentication files (not in version control)
- `data/`: CSV files with email data and classifications

--- 


## 💡 Developer **Kushal Mittal** 
📧 Email: kushalmittal2022@gmail.com 
💼 LinkedIn: [linkedin.com/in/kushalmittal04](https://www.linkedin.com/in/kushalmittal04) 
🧑‍💻 GitHub: [@kushalmittal04](https://github.com/kushalmittal04)

--- 