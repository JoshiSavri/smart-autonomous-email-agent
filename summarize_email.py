from groq import Groq
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import os
import base64

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = Groq(
    api_key=GROQ_API_KEY
)

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


def authenticate_gmail():

    creds = Credentials.from_authorized_user_file(
        "token.json",
        SCOPES
    )

    service = build(
        "gmail",
        "v1",
        credentials=creds
    )

    return service


def get_latest_email():

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        maxResults=1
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

    for d in headers:
        if d['name'] == 'Subject':
            subject = d['value']

    body = ""

    try:
        parts = payload['parts'][0]
        data = parts['body']['data']

        data = data.replace("-", "+")
        data = data.replace("_", "/")

        decoded_data = base64.b64decode(data)

        body = decoded_data.decode("utf-8")

    except:
        body = "No Body Found"

    return subject, body


subject, body = get_latest_email()

print("\n===== ORIGINAL EMAIL =====\n")
print("Subject:", subject)

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {
            "role": "system",
            "content": "You are an email summarizer."
        },
        {
            "role": "user",
            "content": f"""
            Subject: {subject}

            Email Body:
            {body}

            Summarize this email in short.
            """
        }
    ]
)

summary = response.choices[0].message.content

print("\n===== AI SUMMARY =====\n")
print(summary)