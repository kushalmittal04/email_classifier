import base64
import re
import csv
import logging
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from tqdm import tqdm

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('email_classifier.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EmailFetcher:
    def __init__(self, service):
        self.service = service
        self.LOCAL_TZ = datetime.now().astimezone().tzinfo
    
    def extract_body(self, payload, max_length=None):
        """Recursively extract email body from all parts with optional max length"""
        body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] in ['text/plain', 'text/html']:
                    if 'data' in part['body']:
                        decoded = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors="ignore")
                        if max_length and len(body) + len(decoded) > max_length:
                            body += decoded[:max_length - len(body)]
                            break
                        else:
                            body += decoded
                elif 'parts' in part:
                    body += self.extract_body(part, max_length - len(body) if max_length else None)
                    if max_length and len(body) >= max_length:
                        break
        elif 'body' in payload and 'data' in payload['body']:
            decoded = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8', errors="ignore")
            if max_length:
                body = decoded[:max_length]
            else:
                body = decoded
        return body

    def clean_text(self, text, max_length=10000):
        """Clean and truncate text fields"""
        if not text or text == 'NAN':
            return 'NAN'
        text = re.sub(r'\s+', ' ', text).strip()
        return text[:max_length] if max_length else text

    def get_attachment_names(self, payload):
        """Extract all attachment filenames"""
        attachments = []
        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('filename'):
                    attachments.append(self.clean_text(part['filename'], 100))
                elif 'parts' in part:
                    attachments.extend(self.get_attachment_names(part))
        return attachments

    def parse_email(self, msg, max_body_length=10000):
        """Parse email with all required fields"""
        email_data = {
            'ID': msg['id'],
            'Thread_ID': msg.get('threadId', 'NAN'),
            'Date': 'NAN',
            'Time': 'NAN',
            'From': 'NAN',
            'To': 'NAN',
            'Subject': 'NAN',
            'Body_Text': 'NAN',
            'Body_Text_Full': 'NAN',  # Store full body separately
            'Attachment_Count': 0,
            'Attachment_Names': 'NAN',
            'Has_Attachments': False,
            'Labels': 'NAN',
            'Datetime_obj': None
        }

        for header in msg['payload'].get('headers', []):
            name = header['name'].lower()
            value = header['value']
            if name == 'from':
                email_data['From'] = self.clean_text(value, 255)
            elif name == 'to':
                email_data['To'] = self.clean_text(value, 255)
            elif name == 'subject':
                email_data['Subject'] = self.clean_text(value, 500)
            elif name == 'date':
                try:
                    dt = parsedate_to_datetime(value)
                    # Ensure timezone aware in system's local tz
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=self.LOCAL_TZ)
                    else:
                        dt = dt.astimezone(self.LOCAL_TZ)

                    email_data['Date'] = dt.strftime('%Y-%m-%d')
                    email_data['Time'] = dt.strftime('%H:%M:%S')
                    email_data['Datetime_obj'] = dt
                except Exception as e:
                    logger.error(f"Date parsing error for message {msg['id']}: {str(e)}")

        # Extract both truncated and full body
        email_data['Body_Text'] = self.clean_text(self.extract_body(msg['payload'], max_body_length), max_body_length)
        email_data['Body_Text_Full'] = self.clean_text(self.extract_body(msg['payload']), None)  # No truncation
        
        attachment_names = self.get_attachment_names(msg['payload'])
        email_data['Attachment_Count'] = len(attachment_names)
        email_data['Has_Attachments'] = bool(attachment_names)
        email_data['Attachment_Names'] = ', '.join(attachment_names) if attachment_names else 'NAN'

        if 'labelIds' in msg:
            email_data['Labels'] = '|'.join(msg['labelIds'])

        return email_data

    def export_to_csv(self, emails, filename):
        """Export data to CSV"""
        if not emails:
            logger.warning("No emails to export")
            return False
        
        try:
            keys = emails[0].keys()
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(emails)
            logger.info(f"Successfully exported {len(emails)} emails to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to export emails to CSV: {str(e)}")
            return False

    def fetch_emails(self, start_dt, end_dt):
        """Process emails within given datetime range"""
        all_emails = []
        next_page_token = None
        total_emails = 0

        # Gmail query dates
        query_start = start_dt.strftime("%Y/%m/%d")
        query_end = (end_dt + timedelta(days=1)).strftime("%Y/%m/%d")

        query = f'after:{query_start} before:{query_end}'
        logger.info(f"Fetching emails with query: {query}")

        # First, get total count for progress bar
        try:
            results = self.service.users().messages().list(
                userId='me',
                maxResults=1,  # Just to get the result size
                labelIds=['INBOX'],
                q=query
            ).execute()
            total_emails = results.get('resultSizeEstimate', 0)
            logger.info(f"Estimated emails to fetch: {total_emails}")
        except Exception as e:
            logger.error(f"Failed to estimate email count: {str(e)}")
            total_emails = 0

        pbar = tqdm(total=total_emails, desc="Fetching emails", unit="email")

        while True:
            try:
                results = self.service.users().messages().list(
                    userId='me',
                    maxResults=500,
                    pageToken=next_page_token,
                    labelIds=['INBOX'],
                    q=query
                ).execute()

                messages = results.get('messages', [])
                if not messages:
                    break

                for msg in tqdm(messages, desc="Processing batch", leave=False):
                    try:
                        full_msg = self.service.users().messages().get(
                            userId='me',
                            id=msg['id'],
                            format='full'
                        ).execute()
                        parsed = self.parse_email(full_msg)

                        # Extra filtering for exact time range
                        if parsed['Datetime_obj'] and start_dt <= parsed['Datetime_obj'] <= end_dt:
                            all_emails.append(parsed)
                            pbar.update(1)

                    except Exception as e:
                        logger.warning(f"Skipped message {msg.get('id')}: {str(e)}")
                        continue

                next_page_token = results.get('nextPageToken')
                if not next_page_token:
                    break

            except Exception as e:
                logger.error(f"Error fetching email batch: {str(e)}")
                break

        pbar.close()
        logger.info(f"Total emails fetched within range: {len(all_emails)}")
        return all_emails