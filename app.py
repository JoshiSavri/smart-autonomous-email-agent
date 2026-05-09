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

# =========================================================
# LOAD ENV VARIABLES
# =========================================================

load_dotenv()

# =========================================================
# CHECK REQUIRED FILES
# =========================================================

if not os.path.exists("credentials.json"):

    st.error(" credentials.json file not found")
    st.stop()

if not os.getenv("GROQ_API_KEY"):

    st.error(" GROQ_API_KEY missing in .env")
    st.stop()

# =========================================================
# GROQ CLIENT
# =========================================================

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# =========================================================
# GMAIL SCOPES
# =========================================================

SCOPES = ['https://mail.google.com/']

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="Smart Autonomous Email Agent",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# PREMIUM BLACK / WHITE UI
# =========================================================

st.markdown("""
<style>

/* =========================================================
QUICK REPLIES - EMAIL CARD STYLE
========================================================= */

[data-testid="column"]:nth-child(2) .stButton{
    width:100%;
}

/* QUICK REPLY BUTTONS */

[data-testid="column"]:nth-child(2) .stButton > button{

    width:100% !important;

    background:
        linear-gradient(
            145deg,
            rgba(17,24,39,0.95),
            rgba(30,41,59,0.88)
        ) !important;

    border:1px solid rgba(255,255,255,0.08) !important;

    border-radius:24px !important;

    color:#ffffff !important;

    padding:20px 22px !important;

    min-height:82px !important;

    font-size:18px !important;

    font-weight:600 !important;

    text-align:left !important;

    line-height:1.6 !important;

    transition:all 0.25s ease !important;

    margin-bottom:18px !important;

    backdrop-filter:blur(18px);

    box-shadow:
        0 8px 28px rgba(0,0,0,0.30);

    white-space:normal !important;

    overflow:hidden !important;
}

/* FORCE TEXT VISIBLE */

[data-testid="column"]:nth-child(2) .stButton > button p,
[data-testid="column"]:nth-child(2) .stButton > button span,
[data-testid="column"]:nth-child(2) .stButton > button div{

    color:#ffffff !important;

    opacity:1 !important;

    visibility:visible !important;
}

/* HOVER EFFECT */

[data-testid="column"]:nth-child(2) .stButton > button:hover{

    transform:translateY(-3px);

    border:1px solid rgba(96,165,250,0.55) !important;

    background:
        linear-gradient(
            145deg,
            rgba(37,99,235,0.30),
            rgba(30,64,175,0.18)
        ) !important;

    box-shadow:
        0 14px 34px rgba(59,130,246,0.25);
}

/* APPROVE BUTTON */

button[kind="primary"]{

    width:100% !important;

    background:
        linear-gradient(
            90deg,
            #2563eb,
            #7c3aed
        ) !important;

    border:none !important;

    border-radius:24px !important;

    color:white !important;

    min-height:72px !important;

    font-size:20px !important;

    font-weight:700 !important;

    box-shadow:
        0 10px 28px rgba(124,58,237,0.35);
}

/* SCROLLBAR */

::-webkit-scrollbar{
    width:8px;
}

::-webkit-scrollbar-thumb{

    background:
        linear-gradient(
            180deg,
            #3b82f6,
            #2563eb
        );

    border-radius:20px;
}

::-webkit-scrollbar-track{
    background:transparent;
}
/* =========================================================
TOP NAVBAR
========================================================= */

.top-navbar{

    position:fixed;
    background-color:Grey !important;

    top:0;

    left:0;

    width:100%;

    height:72px;

    z-index:999;

    display:flex;

    justify-content:space-between;

    align-items:center;

    padding:0 35px;

    background:
        linear-gradient(
            90deg,
            #020617,
            #0f172a,
            #111827
        );

    border-bottom:1px solid rgba(255,255,255,0.08);

    backdrop-filter:blur(18px);

    box-shadow:
        0 8px 30px rgba(0,0,0,0.35);
}

/* NAVBAR TITLE */

.top-navbar h1{

    color:grey !important;

    font-size:28px;

    font-weight:800;

    margin:0;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# GMAIL AUTH
# =========================================================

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

# =========================================================
# FETCH EMAILS
# =========================================================

@st.cache_data(ttl=60)

def get_emails():

    service = authenticate_gmail()

    results = service.users().messages().list(
        userId='me',
        labelIds=['INBOX'],
        maxResults=50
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

        for h in headers:

            if h['name'] == 'Subject':

                subject = h['value']

            if h['name'] == 'From':

                sender = h['value']

            if h['name'] == 'Date':

                date = h['value']

        body = ""

        try:

            if 'parts' in payload:

                for part in payload['parts']:

                    mimeType = part.get("mimeType")

                    data = part.get(
                        "body",
                        {}
                    ).get("data")

                    if mimeType == "text/plain" and data:

                        data = data.replace("-", "+")
                        data = data.replace("_", "/")

                        decoded_data = base64.b64decode(data)

                        body = re.sub('<[^<]+?>', '', decoded_data.decode("utf-8"))

                        break

            else:

                data = payload['body'].get('data')

                if data:

                    data = data.replace("-", "+")
                    data = data.replace("_", "/")

                    decoded_data = base64.b64decode(data)

                    body = decoded_data.decode("utf-8")

        except Exception as e:

            body = f"Error Reading Email: {e}"

        email_list.append({

            "sender": sender,
            "subject": subject,
            "date": date,
            "body": body

        })

    return email_list

# =========================================================
# AI SUMMARY
# =========================================================

def generate_summary(subject, body):

    body = body[:2000]

    response = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[

            {
                "role": "system",
                "content": """
You are an email summarizer.

Return ONLY plain text.

Do NOT generate:
- HTML
- CSS
- Markdown
- Code blocks
- XML
"""
            },

            {
                "role": "user",
                "content": f"""
Summarize this email professionally.

Subject:
{subject}

Email:
{body}
"""
            }
        ]
    )

    return response.choices[0].message.content

# =========================================================
# AI REPLY
# =========================================================

def generate_reply(subject, body):

    body = body[:2000]

    response = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[

            {
                "role": "system",
               "content": """
Generate professional email replies.

Rules:
- Return ONLY plain text
- No HTML
- No markdown
- No code
- No formatting tags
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

# =========================================================
# EMAIL CLASSIFICATION
# =========================================================

def classify_email(subject, body):

    body = body[:1500]

    response = client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[

            {
                "role": "system",
                "content": """
Classify email into:

WORK
PERSONAL
PROMOTION
SPAM
URGENT

Return ONLY category.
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

    return response.choices[0].message.content.strip()

# =========================================================
# SEND EMAIL
# =========================================================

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




# =========================================================
# LOAD EMAILS
# =========================================================

with st.spinner("Loading Emails..."):

    emails = get_emails()

# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.markdown(
    """
    <div class="sidebar-title">
         Inbox
    </div>
    """,
    unsafe_allow_html=True
)

search_query = st.sidebar.text_input(
    " Search Email"
)

# =========================================================
# FILTER EMAILS
# =========================================================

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

# =========================================================
# SESSION STATE
# =========================================================

if "selected_email_index" not in st.session_state:

    st.session_state.selected_email_index = 0

if (
    st.session_state.selected_email_index
    >= len(filtered_emails)
):

    st.session_state.selected_email_index = 0

# =========================================================
# EMAIL LIST
# =========================================================

email_container = st.sidebar.container(height=700)

with email_container:

    for i, email in enumerate(filtered_emails):

        sender_short = email['sender'][:28]

        subject_short = email['subject'][:40]

        preview = f"""
 {sender_short}

 {subject_short}
"""

        if st.button(
            preview,
            key=f"email_{i}"
        ):

            st.session_state.selected_email_index = i

# =========================================================
# SELECTED EMAIL
# =========================================================

if len(filtered_emails) > 0:

    selected_data = filtered_emails[
        st.session_state.selected_email_index
    ]

else:

    selected_data = None

# =========================================================
# NO EMAILS
# =========================================================

if selected_data is None:

    st.warning("No Emails Found")

# =========================================================
# SHOW EMAIL
# =========================================================

else:

    sender = selected_data['sender']

    subject = selected_data['subject']

    body = selected_data['body']

    date = selected_data['date']

    col1, col2 = st.columns([2, 1])

    # =====================================================
    # LEFT SIDE
    # =====================================================

    with col1:

        st.markdown(
            f"""
            <div class="email-card">

            <h3> Sender</h3>
            <p>{sender}</p>

            <h3> Date</h3>
            <p>{date}</p>

            <h3> Subject</h3>
            <p>{subject}</p>

            </div>
            """,
            unsafe_allow_html=True
        )

        st.subheader(" Email Body")

        st.text_area(
            "Email Content",
            body[:5000],
            height=500
        )

    # =====================================================
    # RIGHT SIDE
    # =====================================================

    with col2:

        with st.spinner("Generating Summary..."):

            summary = generate_summary(
                subject,
                body
            )

        st.subheader(" AI Summary")

        st.text_area(
            "Summary",
            summary,
            height=160
        )

        # CATEGORY

        category = classify_email(
            subject,
            body
        )

        st.subheader(" Category")

        if "URGENT" in category:

            st.error(category)

        elif "SPAM" in category:

            st.warning(category)

        elif "WORK" in category:

            st.info(category)

        else:

            st.success(category)

        # AI REPLY

        with st.spinner("Generating Reply..."):

            ai_reply = generate_reply(
                subject,
                body
            )

        st.subheader(" AI Reply")

        edited_reply = st.text_area(
            "Edit Reply",
            ai_reply,
            height=250
        )

        # QUICK REPLIES

        st.subheader(" Quick Replies")

        quick_replies = [

            "Thank you for your email.",

            "I will get back to you shortly.",

            "Sounds good to me.",

            "Please share more details.",

            "Thanks for the update."

        ]

        for quick in quick_replies:

            if st.button(quick):

                edited_reply += "\n\n" + quick

        # EXTRACT EMAIL

        match = re.search(r'<(.+?)>', sender)

        if match:

            sender_email = match.group(1)

        else:

            sender_email = sender

        # SEND BUTTON

        if st.button(
            " Approve & Send Reply",
            use_container_width=True
        ):

            if (
                "noreply" in sender_email.lower()
                or "mailer-daemon" in sender_email.lower()
            ):

                st.error(
                    " Cannot reply to automated email"
                )

            else:

                try:

                    send_email(
                        to=sender_email,
                        subject=subject,
                        message_text=edited_reply
                    )

                    st.success(
                        " Email Sent Successfully!"
                    )

                except Exception as e:

                    st.error(
                        f" Error Sending Email: {e}"
                    )