from datetime import datetime
from pathlib import Path
import logging

from src.auth import get_gmail_service
from src.email_fetcher import EmailFetcher
from src.email_processor import EmailProcessor
from src.label_applier import LabelApplier
from config import settings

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

def main():
    print("🚀 Gmail Email Classifier")
    print("=" * 60)
    
    try:
        # Step 1: Get date range from user
        start_date = input("Enter start date (YYYY-MM-DD): ").strip()
        start_time = input("Enter start time (HH:MM, 24h) [default=00:00]: ").strip()
        end_date = input("Enter end date (YYYY-MM-DD): ").strip()
        end_time = input("Enter end time (HH:MM, 24h) [default=23:59]: ").strip()

        if not start_time:
            start_time = "00:00"
        if not end_time:
            end_time = "23:59"

        # Get local timezone
        LOCAL_TZ = datetime.now().astimezone().tzinfo
        
        start_dt = datetime.strptime(f"{start_date} {start_time}", "%Y-%m-%d %H:%M").replace(tzinfo=LOCAL_TZ)
        end_dt = datetime.strptime(f"{end_date} {end_time}", "%Y-%m-%d %H:%M").replace(tzinfo=LOCAL_TZ)

        # auto-swap if reversed
        if end_dt < start_dt:
            start_dt, end_dt = end_dt, start_dt
            print(f"📝 Note: Dates swapped. New range: {start_dt} → {end_dt}")

        # Step 2: Fetch emails
        print("\n1. 🔐 Authenticating with Gmail...")
        readonly_service = get_gmail_service('readonly')
        fetcher = EmailFetcher(readonly_service)
        
        print("2. 📧 Fetching emails...")
        emails = fetcher.fetch_emails(start_dt, end_dt)
        
        if not emails:
            print("❌ No emails found in the specified range.")
            return
        
        # Step 3: Save raw emails
        filename = f"emails_{start_dt.strftime('%Y%m%d_%H%M')}_to_{end_dt.strftime('%Y%m%d_%H%M')}.csv"
        output_path = settings.DATA_DIR / filename
        
        if fetcher.export_to_csv(emails, output_path):
            print(f"✅ Raw emails saved to {output_path}")
        else:
            print("❌ Failed to save raw emails")
            return
        
        # Step 4: Process and classify emails
        print("3. 🧠 Classifying emails...")
        
        # Custom stopwords - add domain-specific terms you want to preserve
        custom_stopwords = {
            # Add your domain-specific stopwords here
            'nic', 'gmail', 'classifier', 'university', 'college'
        }
        
        processor = EmailProcessor(custom_stopwords=custom_stopwords)
        labeled_df, labeled_path = processor.process_emails(output_path, min_text_length=15)
        
        # Step 5: Apply labels to Gmail
        apply_labels = input("\n🤔 Would you like to apply these labels to your Gmail? (y/n): ").strip().lower()
        if apply_labels == 'y':
            print("4. 🏷️ Applying labels to Gmail...")
            modify_service = get_gmail_service('modify')
            applier = LabelApplier(modify_service)
            applier.apply_labels(labeled_path)
            print("✅ Labels applied successfully!")
        else:
            print("📝 Labels not applied to Gmail.")
        
        print("\n🎉 Process completed successfully!")
        print(f"📊 Check the log file 'email_classifier.log' for detailed results.")
        
    except Exception as e:
        logger.error(f"Critical error in main process: {str(e)}")
        print(f"❌ An error occurred: {str(e)}")
        print("📝 Check the log file for details.")

if __name__ == '__main__':
    main()