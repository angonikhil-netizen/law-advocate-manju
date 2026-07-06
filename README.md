# Legal Drafting Management System

This project is a Flask-based website for advocates to create, edit, save, and print legal drafts. It includes professional templates for civil plaints, written statements, affidavits, vakalatnama, bail applications, criminal complaints, legal notices, memorandums of appeal, injunction applications, and property sale agreements.

## Features
- Browse legal templates by category
- Fill in case-specific details for each template
- Generate a formatted legal draft preview
- Save drafts in SQLite
- Print the generated draft directly from the browser

## Setup
1. Install Python 3.10+.
2. Open the project folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   python app.py
   ```
5. Open http://127.0.0.1:5000 in your browser.

## Test
```bash
python -m unittest discover -s tests -v
```

## Deploying & publishing

Prepare repository and push to GitHub
```bash
# ensure dependencies are up to date
pip install -r requirements.txt

git init
git add .
git commit -m "Initial commit: deploy-ready"
git branch -M main
# replace with your GitHub repo URL (SSH or HTTPS)
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

Deploy to Render (recommended)
- Sign in to https://render.com and connect GitHub.
- New → Web Service → select repo and branch `main`.
- Build Command: `pip install -r requirements.txt` (or leave blank).
- Start Command: `gunicorn app:app` (Render sets `$PORT`).
- Create service and wait for deploy. Render provides a public URL.

Mapping a custom domain
- In Render: Service → Settings → Custom Domains → Add `law-advocate-manju.com`.
- Add the DNS records Render shows at your domain registrar.
- Wait for DNS propagation; Render provisions TLS automatically.

Temporary public link (while developing)
- Use `ngrok http 5000` for a quick public URL.
- To remove ngrok's interstitial, proxy the ngrok URL through a Cloudflare Worker that sets `ngrok-skip-browser-warning: 1`.

Streamlit interface (optional)
- The project includes a Streamlit app for authors who prefer a quick local GUI.
- Install dependencies and run:
```bash
# install deps (if not already)
pip install -r requirements.txt

# run Streamlit UI
streamlit run streamlit_app.py
```

The Streamlit app lets you choose a template, fill fields, preview, and download the draft as TXT or PDF.
