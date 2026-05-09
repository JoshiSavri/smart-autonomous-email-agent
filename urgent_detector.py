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

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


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


# MAIN

sender, subject, body = get_latest_email()

print("\n===== EMAIL =====\n")

print("From:", sender)
print("Subject:", subject)

body = body[:2000]

# AI Urgency Detection
response = client.chat.completions.create(

    model="llama-3.3-70b-versatile",

    messages=[

        {
            "role": "system",
            "content": """
            You are an AI urgency detector.

            Determine whether the email is:

            - URGENT
            - NOT URGENT

            Return ONLY one answer.
            """
        },

        {
            "role": "user",
            "content": f"""
            Subject:
            {subject}

            Email:
            {body}
            """
        }
    ]
)

result = response.choices[0].message.content

print("\n===== URGENCY STATUS =====\n")

print(result)

# Alert
if "URGENT" in result.upper():

    print("\n🚨 IMPORTANT EMAIL DETECTED 🚨")

else:

    print("\n✅ Normal Email")