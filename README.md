
# Etunes Online Offer Letter Portal

A standalone Flask portal for employee appointment-letter applications and HR review.

## Included
- Public employee application form
- Private HR login
- Pending / Approved / Rejected / Issued dashboard
- PDF generation using the Etunes two-page appointment-letter format
- Rebuilds a missing issued PDF from the saved database record
- SQLite for local testing; PostgreSQL supported through `DATABASE_URL`

## Local setup (Windows PowerShell)

1. Install Python 3.13 from https://www.python.org/downloads/
2. Open PowerShell and enter the project folder.
3. Create and activate a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

4. Install packages:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5. Create your local environment file:

```powershell
Copy-Item .env.example .env
notepad .env
```

Set a strong `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD`. Do not upload `.env` to GitHub.

6. Start the website:

```powershell
python app.py
```

Open:
- Employee form: http://127.0.0.1:5000/
- HR login: http://127.0.0.1:5000/hr/login

Default HR username shown in `.env.example` is `etuneshr`; set your own password in `.env`.

## HR workflow
1. Employee submits the form.
2. HR logs in.
3. Pending applications can be approved or rejected.
4. Approved applications can be issued as PDFs.
5. Issued applications can be downloaded again.

## PDF format
The generated letter follows the supplied Etunes reference:
- Etunes blue/orange header and footer motif
- Employee detail table
- Sections 1–9
- Rs. 300 proposed medical-insurance contribution after probation, subject to law/consent
- HR and employee acceptance area

The logo is currently recreated as editable text artwork. Replace it with the official high-resolution Etunes logo/letterhead artwork before production if exact logo fidelity is required.

## GitHub
Create a **private** repository named `Etunes-Online-Offer-Portal`. From this folder:

```powershell
git init
git add .
git commit -m "Initial Etunes offer portal"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/Etunes-Online-Offer-Portal.git
git push -u origin main
```

Never commit `.env`, employee records, PDFs, or database files.

## Render deployment
1. Push the project to GitHub.
2. In Render, choose **New + → Web Service** and connect the private repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variables:
   - `SECRET_KEY`: long random value
   - `ADMIN_USERNAME`: your HR username
   - `ADMIN_PASSWORD`: a strong unique password
   - `DATABASE_URL`: PostgreSQL URL from your chosen database provider, if using PostgreSQL
6. Deploy and test `/health`, `/`, and `/hr/login`.

## Important free-tier storage note
Render's free web service filesystem is ephemeral. This project regenerates a missing PDF from the database record, but this does **not** make the database itself permanent. Use a database provider with an appropriate persistent plan and backups before storing real employee records. Render's free PostgreSQL database has an expiry limit; do not treat it as lifetime storage.

## Security checklist before real use
- Use a strong unique HR password and SECRET_KEY.
- Keep the GitHub repository private.
- Never commit `.env`, database files, generated PDFs, or employee data.
- Use HTTPS (Render provides this).
- Choose a database with backups and retention suitable for employee records.
- Restrict HR access and rotate credentials if exposed.
