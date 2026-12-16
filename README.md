# ExportConnect AI
Local Django implementation based on the supplied training transcript. No invented buyer records.

## Windows setup (PowerShell)
1. Extract ZIP and open its folder in VS Code.
2. Run `python -m venv .venv` then `.venv\Scripts\python -m pip install -r requirements.txt`.
3. Run `Copy-Item .env.example .env` and fill keys in .env.
4. Run `.venv\Scripts\python manage.py makemigrations exportconnect` then `.venv\Scripts\python manage.py migrate`.
5. Run `.venv\Scripts\python manage.py runserver` and open http://127.0.0.1:8000/.

## Live integrations
Enable Places API (New) in Google Cloud and configure billing and a restricted API key. Gemini requires a Google AI Studio key; adjust model if unavailable. Gmail requires enabling Gmail API, configuring OAuth consent and downloading a Desktop OAuth client as credentials.json. Run `.venv\Scripts\python authorize_gmail.py` and authorize your account. Never share .env, credentials.json or gmail_token.json. API costs and quotas may apply.

## Workflow
Discover singing bowl wholesalers in Houston, Texas, USA. Review business websites and manually enter public business email addresses. Alternatively import CSV using the headers in sample_template.csv. Classify with Gemini, review results, select one buyer, compose a personalized email, attach a PDF and approve sending. Export CSV for reporting. No bulk unsolicited sending; comply with platform terms and applicable marketing/privacy laws.

## Limitations
Google Places does not return emails; other research sources are manual links, not integrated APIs. Email validation checks syntax, not mailbox existence. Classification is AI-generated and needs review. Gmail acceptance is not delivery confirmation. Duplicate checks are basic; send history blocks subsequent sends to the same buyer, but is not transactional with Gmail. Local single-user development only; add authentication, production settings and secure credential storage before deployment. Python syntax checked; Django and live integrations not executed in the build environment.

## Final revision
Double-click START_WINDOWS.bat to install dependencies, initialize the database and start the server. Open http://127.0.0.1:8000/. Manual entry, CSV and reviewed classification do not require API credentials. The public contact-page lookup checks an explicitly entered HTTPS page for role-based business emails; it does not crawl sites or guarantee email accuracy. Use only pages you are authorized to access. This feature is intended for local trusted use, not public deployment. Analytics are calculated from stored records. VIDEO_SUMMARY.md covers the supplied transcript. Dependency installation was attempted in the build environment but network access was unavailable; runtime and live API tests remain outstanding.
