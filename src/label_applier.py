import pandas as pd
from config import settings

class LabelApplier:
    def __init__(self, service):
        self.service = service
    
    def get_or_create_label(self, label_name):
        """Return Gmail label ID, creating it if necessary (case-insensitive)."""
        # Fetch all existing labels
        labels_response = self.service.users().labels().list(userId="me").execute()
        labels = labels_response.get("labels", [])

        # Case-insensitive dictionary
        existing = {lbl["name"].lower(): lbl["id"] for lbl in labels}

        if label_name.lower() in existing:
            return existing[label_name.lower()]

        # If not found → create
        label_body = {
            "name": label_name,
            "labelListVisibility": "labelShow",
            "messageListVisibility": "show"
        }
        new_label = self.service.users().labels().create(userId="me", body=label_body).execute()
        label_id = new_label["id"]
        print(f"✅ Created new label: {label_name} → {label_id}")
        return label_id

    def apply_labels(self, labeled_file):
        """Apply labels to emails in Gmail"""
        # Load CSV
        df_mails = pd.read_csv(labeled_file)

        for _, row in df_mails.iterrows():
            msg_id = row["id"]
            label_name = row["label"]

            if pd.isna(label_name) or not label_name.strip():
                continue  # skip empty labels

            try:
                label_id = self.get_or_create_label(label_name.strip())

                # Apply label to the Gmail message
                self.service.users().messages().modify(
                    userId="me",
                    id=msg_id,
                    body={"addLabelIds": [label_id]}
                ).execute()

                print(f"📌 Applied label '{label_name}' → mail {msg_id}")

            except Exception as e:
                print(f"❌ Failed for mail {msg_id}, label {label_name}: {e}")