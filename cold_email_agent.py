"""
Cold Email Agent for Internship Outreach
=========================================

What this does:
1. Reads a list of HR contacts from a CSV file.
2. Skips anyone already emailed (tracked in sent_log.csv).
3. Generates a personalized email for each contact:
   - Uses Claude (Anthropic API) if ANTHROPIC_API_KEY is set in .env
   - Falls back to a static template otherwise.
4. Sends the email via Gmail SMTP with your resume attached.
5. Respects a daily send limit and a delay between sends.
6. Logs every send to sent_log.csv so re-running the script never double-sends.

Setup:
  1. pip install -r requirements.txt
  2. Copy .env.example to .env and fill in your details.
  3. Put your resume PDF in this folder (default name: resume.pdf).
  4. Fill in hr_list.csv (copy hr_list_template.csv and edit it).
  5. Run: python cold_email_agent.py

Run it once a day (manually, or via cron / Task Scheduler) until your list is done.
"""

import os
import csv
import time
import smtplib
import logging
from email.message import EmailMessage
from pathlib import Path
from dotenv import load_dotenv

# ---------- Configuration ----------
BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")
YOUR_NAME = os.getenv("YOUR_NAME", "Your Name")
YOUR_PHONE = os.getenv("YOUR_PHONE", "")
YOUR_LINKEDIN = os.getenv("YOUR_LINKEDIN", "")
TARGET_ROLE = os.getenv("TARGET_ROLE", "AI/ML and Data Science Internship")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", 25))
DELAY_SECONDS = int(os.getenv("DELAY_SECONDS_BETWEEN_EMAILS", 45))

HR_LIST_PATH = BASE_DIR / "hr_list.csv"
SENT_LOG_PATH = BASE_DIR / "sent_log.csv"
RESUME_PATH = BASE_DIR / "resume.pdf"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("cold_email_agent")


# ---------- Helpers ----------

def load_sent_emails() -> set:
    """Return the set of emails we've already contacted."""
    if not SENT_LOG_PATH.exists():
        return set()
    with open(SENT_LOG_PATH, newline="", encoding="utf-8") as f:
        return {row["email"] for row in csv.DictReader(f) if row.get("status") == "sent"}


def append_sent_log(email: str, company: str, status: str):
    file_exists = SENT_LOG_PATH.exists()
    with open(SENT_LOG_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["email", "company", "status", "timestamp"])
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "email": email,
            "company": company,
            "status": status,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        })


def static_template(name: str, company: str, role: str) -> tuple[str, str]:
    """Fallback subject + body if no LLM personalization is used."""
    subject = f"{TARGET_ROLE} Application – {YOUR_NAME}"
    greeting = f"Dear {name}," if name else "Dear Hiring Team,"
    body = f"""{greeting}

I hope you're doing well. My name is {YOUR_NAME}, and I'm reaching out to express my strong interest in {role or "an internship opportunity"} at {company or "your company"}.

I'm currently building hands-on experience in AI/ML and Data Science, including practical project work in model building, data analysis, and applied machine learning. I'd love the opportunity to contribute to your team and learn from your group while bringing real value to your projects.

I've attached my resume for your review. I'd really appreciate the chance to discuss any current or upcoming internship openings, and I'm happy to share more about my work if useful.

Thank you for your time and consideration.

Best regards,
{YOUR_NAME}
{YOUR_PHONE}
{YOUR_LINKEDIN}
"""
    return subject, body


def ai_personalized_email(name: str, company: str, role: str) -> tuple[str, str]:
    """Use Claude to write a short, personalized cold email. Falls back to static template on any error."""
    if not ANTHROPIC_API_KEY:
        return static_template(name, company, role)

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        prompt = f"""Write a short, polite, professional cold email from a student to an HR contact, asking about
an internship opportunity in AI/ML and Data Science.

Details:
- Sender name: {YOUR_NAME}
- Recipient name: {name or "Hiring Manager"}
- Company: {company or "their company"}
- Role of interest: {role or TARGET_ROLE}
- Sender phone: {YOUR_PHONE}
- Sender LinkedIn: {YOUR_LINKEDIN}

Requirements:
- Keep it under 150 words.
- Mention that the resume is attached.
- Don't be overly formal or robotic; sound genuine and specific to the company where possible.
- End with sender's name, phone, and LinkedIn on separate lines.
- Output ONLY in this exact format, nothing else:
SUBJECT: <subject line>
BODY:
<email body>
"""
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
        text = response.content[0].text.strip()

        subject_line = ""
        body_lines = []
        in_body = False
        for line in text.splitlines():
            if line.startswith("SUBJECT:"):
                subject_line = line.replace("SUBJECT:", "").strip()
            elif line.startswith("BODY:"):
                in_body = True
            elif in_body:
                body_lines.append(line)

        body = "\n".join(body_lines).strip()
        if subject_line and body:
            return subject_line, body
        else:
            log.warning("Could not parse AI response cleanly, using static template instead.")
            return static_template(name, company, role)

    except Exception as e:
        log.warning(f"AI personalization failed ({e}), falling back to static template.")
        return static_template(name, company, role)


def send_email(to_email: str, subject: str, body: str) -> bool:
    if not RESUME_PATH.exists():
        log.error(f"Resume not found at {RESUME_PATH}. Place your resume PDF there.")
        return False

    msg = EmailMessage()
    msg["From"] = SMTP_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with open(RESUME_PATH, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="pdf",
            filename="Resume.pdf",
        )

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        log.error(f"Failed to send to {to_email}: {e}")
        return False


# ---------- Main ----------

def main():
    if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
        log.error("SMTP_EMAIL / SMTP_APP_PASSWORD missing. Fill them in your .env file first.")
        return

    if not HR_LIST_PATH.exists():
        log.error(f"{HR_LIST_PATH} not found. Copy hr_list_template.csv to hr_list.csv and fill it in.")
        return

    already_sent = load_sent_emails()
    sent_today = 0

    with open(HR_LIST_PATH, newline="", encoding="utf-8") as f:
        contacts = list(csv.DictReader(f))

    log.info(f"Loaded {len(contacts)} contacts. {len(already_sent)} already contacted previously.")

    for contact in contacts:
        if sent_today >= DAILY_LIMIT:
            log.info(f"Reached daily limit of {DAILY_LIMIT}. Stopping for today.")
            break

        email = contact.get("email", "").strip()
        name = contact.get("name", "").strip()
        company = contact.get("company", "").strip()
        role = contact.get("role", "").strip()

        if not email:
            continue
        if email in already_sent:
            log.info(f"Skipping {email} (already contacted).")
            continue

        subject, body = ai_personalized_email(name, company, role)

        log.info(f"Sending to {name or 'Unknown'} <{email}> at {company or 'Unknown company'}...")
        success = send_email(email, subject, body)

        append_sent_log(email, company, "sent" if success else "failed")
        if success:
            sent_today += 1
            log.info(f"  -> Sent ({sent_today}/{DAILY_LIMIT} today).")
        else:
            log.info("  -> Failed, will retry next run (not marked as permanently sent).")

        time.sleep(DELAY_SECONDS)

    log.info(f"Done. Sent {sent_today} emails this run.")


if __name__ == "__main__":
    main()
