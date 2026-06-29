# Cold Email Agent — Internship Outreach

Sends a small batch of personalized internship-request emails (with your resume attached) to a list of HR contacts each day, while avoiding duplicates and respecting a daily limit.

## Setup (one-time)

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Enable Gmail App Passwords**
   - Turn on 2-Step Verification on your Google account: https://myaccount.google.com/security
   - Generate an App Password: https://myaccount.google.com/apppasswords
   - Choose "Mail" as the app. Copy the 16-character password.

3. **Configure your `.env`**
   - Copy `.env.example` to `.env`
   - Fill in `SMTP_EMAIL`, `SMTP_APP_PASSWORD`, your name/phone/LinkedIn, and target role.
   - (Optional) Add `ANTHROPIC_API_KEY` if you want Claude to write a slightly customized version of the email for each company. Leave blank to use the built-in static template — it still works fine and fills in the name/company automatically.

4. **Add your resume**
   - Place your resume PDF in this folder, named exactly `resume.pdf`.

5. **Add your HR contact list**
   - Copy `hr_list_template.csv` to `hr_list.csv`
   - Fill in rows with: `name, email, company, role, notes`
   - You can leave `name` or `role` blank — the script handles that gracefully — but `email` is required.

## Running it

```bash
python cold_email_agent.py
```

- It sends up to `DAILY_LIMIT` emails (default 25), waiting `DELAY_SECONDS_BETWEEN_EMAILS` (default 45s) between each, then stops.
- Every send (success or fail) is logged to `sent_log.csv`. Re-running the script will **never** re-email someone it already successfully reached — only failed sends are retried.
- Run it again the next day (or schedule it — see below) to continue down your list.

## Scheduling it daily (optional)

**Mac/Linux (cron):**
```bash
crontab -e
# add a line like (runs every day at 9am):
0 9 * * * cd /path/to/cold_email_agent && /usr/bin/python3 cold_email_agent.py >> run.log 2>&1
```

**Windows:** use Task Scheduler to run `python cold_email_agent.py` daily, with "Start in" set to this folder.

## Good practices to keep in mind

- **Don't blast all contacts instantly** — the built-in delay and daily cap exist to keep your account looking like a normal sender, not a spam bot.
- **Be honest** — real name, real subject line, no misleading claims.
- **Track replies manually** — this script only sends; it doesn't read your inbox. Check your inbox regularly so you don't miss responses or interview requests.
- **Respect "no" / unsubscribe requests** — if someone replies asking not to be contacted again, manually remove them from `hr_list.csv` or mark them in `sent_log.csv`.
- **Quality over quantity** — a smaller, well-targeted, well-researched list usually beats 100s of generic emails. Consider hand-picking companies you're genuinely interested in.

## Files in this folder

| File | Purpose |
|---|---|
| `cold_email_agent.py` | Main script |
| `.env.example` | Template for your secrets/config — copy to `.env` |
| `hr_list_template.csv` | Template for your contact list — copy to `hr_list.csv` |
| `sent_log.csv` | Auto-created; tracks who's been emailed |
| `resume.pdf` | You provide this |
| `requirements.txt` | Python dependencies |
