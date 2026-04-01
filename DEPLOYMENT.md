# TechVault Pro Deployment Guide

## Local Run
1. Open terminal in this project folder.
2. Run: `python app.py`
3. Open:
   - Landing page: `http://127.0.0.1:8000/`
   - Student portal: `http://127.0.0.1:8000/student`
   - Admin portal: `http://127.0.0.1:8000/admin`

## Demo Admin Login
- Email: `admin@techvaultpro.local`
- Password: `Admin@123`

## Render
1. Push this project to GitHub.
2. Create a new Web Service on Render.
3. Connect the repo.
4. Render will use `render.yaml`.
5. After deploy, open the Render URL in any browser.
6. Attach your custom domain in Render settings and enable HTTPS.

## Railway
1. Push this project to GitHub.
2. Create a new Railway project from the repo.
3. Railway will use `railway.json`.
4. Expose the generated domain.
5. Add your custom domain in Railway if needed.

## VPS / Browser Publishing
1. Copy project files to the server.
2. Install Python 3.11+.
3. Run `python app.py` or use the `Procfile` command with a process manager.
4. Open port `8000` in firewall or reverse proxy through Nginx/Apache.
5. Point your domain to the VPS public IP.
6. Configure HTTPS using a reverse proxy and Let's Encrypt.

## Important Notes
- The app uses SQLite in memory with a persisted SQL dump at `data/app_v2.sql` for this local OneDrive environment.
- In normal deployment environments, the same SQLite-backed logic runs without the OneDrive file-lock issue.
- Uploaded videos are stored in `uploads/videos`.
- Uploaded resumes are stored in `uploads/resumes`.
- For real production, replace the demo admin password immediately.
