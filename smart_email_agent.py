import streamlit as st

from groq import Groq
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from email.mime.text import MIMEText

import os
import base64
import re

# =========================================
# LOAD ENV VARIABLES
# =========================================

load_dotenv()

# =========================================
# GROQ CLIENT
# =========================================

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# =========================================
# GMAIL SCOPES
# =========================================

SCOPES = ['https://mail.google.com/']

# =========================================
# GMAIL AUTHENTICATION
# =========================================

def authenticate_gmail():

    creds = None

    # Load token if exists
    if os.path.exists("token.json"):

        creds = Credentials.from_authorized_user_file(
            "token.json",
            SCOPES
        )

    # Login if token invalid
    if not creds or not creds.valid:

        flow = InstalledAppFlow.from_client_secrets_file(
            "credentials.json",
            SCOPES
        )

        creds = flow.run_local_server(port=0)

        # Save token
        with open("token.json", "w") as token:

            token.write(creds.to_json())

    service = build(
        "gmail",
        "v1",
        credentials=creds
    )

    return service

# =========================================
# GET INBOX EMAILS
# =========================================

def get_emails():

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        labelIds=['INBOX'],
        maxResults=20
    ).execute()

    messages = results.get('messages', [])

    email_list = []

    for msg in messages:

        txt = service.users().messages().get(
            userId='me',
            id=msg['id']
        ).execute()

        payload = txt['payload']

        headers = payload.get('headers', [])

        subject = ""
        sender = ""
        date = ""

        for d in headers:

            if d['name'] == 'Subject':
                subject = d['value']

            if d['name'] == 'From':
                sender = d['value']

            if d['name'] == 'Date':
                date = d['value']

        body = ""

        try:

            # Multipart Email
            if 'parts' in payload:

                parts = payload['parts']

                for part in parts:

                    mimeType = part.get("mimeType")

                    data = part.get("body", {}).get("data")

                    if mimeType == "text/plain" and data:

                        data = data.replace("-", "+")
                        data = data.replace("_", "/")

                        decoded_data = base64.b64decode(data)

                        body = decoded_data.decode("utf-8")

                        break

            # Single Body Email
            else:

                data = payload['body'].get('data')

                if data:

                    data = data.replace("-", "+")
                    data = data.replace("_", "/")

                    decoded_data = base64.b64decode(data)

                    body = decoded_data.decode("utf-8")

        except Exception:

            body = "No Body Found"

        email_list.append({

            "sender": sender,
            "subject": subject,
            "date": date,
            "body": body

        })

    return email_list

# =========================================
# GET SENT EMAILS
# =========================================

def get_sent_emails():

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        labelIds=['SENT'],
        maxResults=20
    ).execute()

    messages = results.get('messages', [])

    email_list = []

    for msg in messages:

        txt = service.users().messages().get(
            userId='me',
            id=msg['id']
        ).execute()

        payload = txt['payload']

        headers = payload.get('headers', [])

        subject = ""
        receiver = ""
        date = ""

        for d in headers:

            if d['name'] == 'Subject':
                subject = d['value']

            if d['name'] == 'To':
                receiver = d['value']

            if d['name'] == 'Date':
                date = d['value']

        email_list.append({

            "receiver": receiver,
            "subject": subject,
            "date": date

        })

    return email_list

# =========================================
# GENERATE AI REPLY
# =========================================

def generate_reply(subject, body):

    body = body[:2000]

    response = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[

            {
                "role": "system",
                "content": """
You are a professional email assistant.

Generate polite and professional replies.
Keep replies short and human-like.
"""
            },

            {
                "role": "user",
                "content": f"""
Reply professionally to this email.

Subject:
{subject}

Email:
{body}
"""
            }
        ]
    )

    return response.choices[0].message.content

# =========================================
# SEND EMAIL
# =========================================

def send_email(to, subject, message_text):

    service = authenticate_gmail()

    message = MIMEText(message_text)

    message['to'] = to
    message['subject'] = "Re: " + subject

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    body = {
        'raw': raw_message
    }

    service.users().messages().send(
        userId='me',
        body=body
    ).execute()

# =========================================
# PAGE CONFIG
# =========================================

st.set_page_config(

    page_title="Smart Autonomous Email Agent",
    page_icon="📧",
    layout="wide"

)

# =========================================
# TITLE
# =========================================

st.title("📧 Smart Autonomous Email Agent")

st.caption("AI Powered Gmail Assistant")

st.divider()

# =========================================
# SIDEBAR
# =========================================

st.sidebar.title("📂 Mailbox")

mail_type = st.sidebar.radio(

    "Select Mailbox",
    ["Inbox", "Sent"]

)

search_query = st.sidebar.text_input(

    "🔍 Search Email"

)

# =========================================
# INBOX SECTION
# =========================================

if mail_type == "Inbox":

    emails = get_emails()

    # SEARCH FILTER
    if search_query == "":

        filtered_emails = emails

    else:

        filtered_emails = []

        for email in emails:

            if (
                search_query.lower() in email['subject'].lower()
                or search_query.lower() in email['sender'].lower()
            ):

                filtered_emails.append(email)

    st.sidebar.subheader("📥 Inbox Emails")

    selected_data = None

    for i, email in enumerate(filtered_emails):

        button_label = f"""
📧 {email['sender'][:20]}

{email['subject'][:30]}

📅 {email['date'][:16]}
"""

        if st.sidebar.button(button_label, key=i):

            selected_data = email

    # Default first email
    if selected_data is None and len(filtered_emails) > 0:

        selected_data = filtered_emails[0]

    # No Emails
    if selected_data is None:

        st.warning("No Emails Found")

    else:

        sender = selected_data['sender']
        subject = selected_data['subject']
        body = selected_data['body']
        date = selected_data['date']

        # MAIN LAYOUT
        col1, col2 = st.columns([2, 1])

        # =========================================
        # LEFT SIDE
        # =========================================

        with col1:

            st.subheader("📩 Sender")
            st.write(sender)

            st.subheader("📅 Date")
            st.write(date)

            st.subheader("📝 Subject")
            st.write(subject)

            st.subheader("📄 Email Body")

            st.text_area(

                "Email Content",
                body[:5000],
                height=400

            )

        # =========================================
        # RIGHT SIDE
        # =========================================

        with col2:

            st.subheader("🤖 AI Reply")

            # Generate AI Reply
            ai_reply = generate_reply(subject, body)

            edited_reply = st.text_area(

                "Edit Reply",
                ai_reply,
                height=350

            )

            # Extract Sender Email
            match = re.search(r'<(.+?)>', sender)

            if match:

                sender_email = match.group(1)

            else:

                sender_email = sender

            # SEND BUTTON
            if st.button("✅ Approve & Send Reply"):

                st.subheader("📤 Sending Email To")
                st.write(sender_email)

                st.subheader("📨 Final Sent Reply")
                st.write(edited_reply)

                # Prevent Automated Emails
                if (
                    "noreply" in sender_email.lower()
                    or "mailer-daemon" in sender_email.lower()
                ):

                    st.error(
                        "❌ Cannot reply to automated email address"
                    )

                else:

                    try:

                        send_email(

                            to=sender_email,
                            subject=subject,
                            message_text=edited_reply

                        )

                        st.success(
                            "✅ Email Sent Successfully!"
                        )

                    except Exception as e:

                        st.error(
                            f"❌ Error Sending Email: {e}"
                        )

# =========================================
# SENT EMAILS SECTION
# =========================================

else:

    sent_emails = get_sent_emails()

    st.subheader("📤 Sent Emails")

    if len(sent_emails) == 0:

        st.warning("No Sent Emails Found")

    for email in sent_emails:

        with st.expander(email['subject']):

            st.write("### Receiver")
            st.write(email['receiver'])

            st.write("### Date")
            st.write(email['date'])