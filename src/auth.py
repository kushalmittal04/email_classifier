import os
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

from config import settings

def get_gmail_service(scope_type='readonly'):
    """Authenticate with Gmail API for the specified scope"""
    if scope_type == 'readonly':
        scopes = settings.SCOPES['readonly']
        token_file = settings.READONLY_TOKEN_FILE
    elif scope_type == 'modify':
        scopes = settings.SCOPES['modify']
        token_file = settings.MODIFY_TOKEN_FILE
    else:
        raise ValueError("scope_type must be 'readonly' or 'modify'")
    
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, scopes)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                settings.CREDENTIALS_FILE, scopes)
            creds = flow.run_local_server(port=0)
        
        with open(token_file, 'w') as token:
            token.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)