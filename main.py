from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import base64
import os

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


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

    service = build("gmail", "v1", credentials=creds)

    return service


def read_emails():
    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        maxResults=5
    ).execute()

    messages = results.get('messages', [])

    print("\n===== EMAILS =====\n")

    for msg in messages:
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

        print("From:", sender)
        print("Subject:", subject)

        try:
            parts = payload.get('parts')[0]
            data = parts['body']['data']

            data = data.replace("-", "+")
            data = data.replace("_", "/")

            decoded_data = base64.b64decode(data)

            body = decoded_data.decode("utf-8")

            print("\nEmail Body:\n")
            print(body[:1000])

        except:
            print("No Body Found")

        print("\n" + "-" * 70)

if __name__ == '__main__':
    read_emails()