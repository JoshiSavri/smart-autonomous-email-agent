from groq import Groq
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import os
import base64

# Load environment variables
load_dotenv()

# Groq Client
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# Gmail Permissions
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']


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


# Read Latest Email
def get_latest_email():

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        maxResults=1
    ).execute()

    messages = results.get('messages', [])

    if not messages:
        return "No Sender", "No Subject", "No Body"

    msg = messages[0]

    txt = service.users().messages().get(
        userId='me',
        id=msg['id']
    ).execute()

    payload = txt['payload']
    headers = payload['headers']

    subject = ""
    sender = ""

    # Extract Subject and Sender
    for d in headers:

        if d['name'] == 'Subject':
            subject = d['value']

        if d['name'] == 'From':
            sender = d['value']

    body = ""

    try:

        # Multipart Emails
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

        # Simple Emails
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


# Get Latest Email
sender, subject, body = get_latest_email()

print("\n===== ORIGINAL EMAIL =====\n")

print("From:", sender)
print("Subject:", subject)

print("\n===== EMAIL BODY =====\n")
print(body[:2000])

print("\n===== GENERATING AI REPLY =====\n")


# Generate AI Reply
response = client.chat.completions.create(

    model="llama-3.3-70b-versatile",

    messages=[

        {
            "role": "system",
            "content": """
            You are a professional email assistant.

            Generate polite and professional replies.
            Keep replies short, clear, and human-like.
            """
        },

        {
            "role": "user",
            "content": f"""
            Reply professionally to this email.

            Subject:
            {subject}

           Email:
            {body[:3000]}
            """
        }
    ]
)

reply = response.choices[0].message.content

print(reply)