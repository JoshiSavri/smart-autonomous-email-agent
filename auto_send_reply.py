from groq import Groq
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from email.mime.text import MIMEText

import os
import base64
import re

# Load environment variables
load_dotenv()

# Groq Client
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# Gmail Permissions
SCOPES = ['https://mail.google.com/']


# Gmail Authentication
def authenticate_gmail():

    creds = None

    if os.path.exists("token.json"):

        creds = Credentials.from_authorized_user_file(
            "token.json",
            SCOPES
        )

    if not creds or not creds.valid:

        flow = InstalledAppFlow.from_client_secrets_file(
            "credentials.json",
            SCOPES
        )

        creds = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(creds.to_json())

    service = build(
        "gmail",
        "v1",
        credentials=creds
    )

    return service


# Get Latest Email
def get_latest_email():

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        maxResults=10
    ).execute()

    messages = results.get('messages', [])

    msg = messages[0]

    txt = service.users().messages().get(
        userId='me',
        id=msg['id']
    ).execute()

    payload = txt['payload']
    headers = payload['headers']

    subject = ""
    sender = ""

    for d in headers:

        if d['name'] == 'Subject':
            subject = d['value']

        if d['name'] == 'From':
            sender = d['value']

    body = ""

    try:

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

        else:

            data = payload['body']['data']

            data = data.replace("-", "+")
            data = data.replace("_", "/")

            decoded_data = base64.b64decode(data)

            body = decoded_data.decode("utf-8")

    except Exception as e:

        body = "No Body Found"

        print("Error:", e)

    return sender, subject, body


# Generate AI Reply
def generate_ai_reply(subject, body):

    body = body[:3000]

    response = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[

            {
                "role": "system",
                "content": """
                You are a professional email assistant.

                Generate polite and professional replies.
                Keep replies short and clear.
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


# Send Email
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

    message = service.users().messages().send(
        userId='me',
        body=body
    ).execute()

    print("\n✅ Email Sent Successfully!")
    print("Message ID:", message['id'])


# MAIN PROGRAM

sender, subject, body = get_latest_email()

print("\n===== ORIGINAL EMAIL =====\n")

print("From:", sender)
print("Subject:", subject)

# Extract Email Address
match = re.search(r'<(.+?)>', sender)

if match:
    sender_email = match.group(1)
else:
    sender_email = sender

# Generate AI Reply
reply = generate_ai_reply(subject, body)

print("\n===== AI GENERATED REPLY =====\n")

print(reply)


# Prevent replying to automated emails
if "noreply" in sender_email.lower() or "mailer-daemon" in sender_email.lower():

    print("\n❌ Cannot reply to automated email address")

else:

    print("\n===== FINAL SENT REPLY =====\n")

    print(reply)

    # Send Reply
    send_email(
        to=sender_email,
        subject=subject,
        message_text=reply
    )