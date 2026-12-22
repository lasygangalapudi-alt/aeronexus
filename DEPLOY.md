# AeroNexus — Cloud Deployment Guide (Render + MongoDB Atlas)

Deploys the full stack to the cloud so the app works 24/7 with your laptop off.
Total cost: **$0** (free tiers).

## Architecture

- **Backend** → Render Web Service (Docker, `backend/Dockerfile`)
- **Frontend** → Render Static Site (`frontend/`, Vite build → `dist/`)
- **Database** → MongoDB Atlas M0 free cluster
- **AI** → Gemini API (key already configured)

## Step 1 — MongoDB Atlas (~5 min)

1. Go to https://www.mongodb.com/atlas → sign up (free).
2. Create a **Free (M0)** cluster. Pick any region close to you.
3. In **Database Access** → add a user (username + password — save them).
4. In **Network Access** → add IP `0.0.0.0/0` (allows Render's IPs).
5. Click **Connect → Drivers**, copy the connection string, and replace
   `<password>` with your DB user's password:
   `mongodb+srv://<user>:<password>@cluster0.xxxx.mongodb.net/?appName=Cluster0`

## Step 2 — Push code to GitHub (~3 min)

```powershell
cd C:\Users\Siddu\OneDrive\Desktop\nexus
git init
git add .
git commit -m "AeroNexus initial deployment"
# create a repo on github.com, then:
git remote add origin https://github.com/<you>/aeronexus.git
git push -u origin main
```

> `.gitignore` already excludes `.env`, `node_modules`, and data — your API key is safe.

## Step 3 — Deploy on Render (~10 min)

1. Go to https://render.com → sign up → **New → Blueprint**.
2. Connect your GitHub repo — Render reads `render.yaml` automatically.
3. When prompted, fill in the `sync: false` secrets:
   - `MONGODB_URI` → Atlas connection string from Step 1
   - `GEMINI_API_KEY` → `AIzaSy...` (your key)
   - `VITE_API_URL` → `https://aeronexus-backend.onrender.com`
   - `VITE_WS_URL` → `wss://aeronexus-backend.onrender.com`
4. Deploy. Backend URL will be `https://aeronexus-backend.onrender.com`,
   frontend `https://aeronexus-frontend.onrender.com`.
5. **After both are live**, go to backend service → Environment → set
   `CORS_ORIGINS=https://aeronexus-frontend.onrender.com` → save (auto-redeploy).

## Step 4 — Verify

- Open `https://aeronexus-frontend.onrender.com`
- Login: `admin@aeronexus.aero` / `AeroAdmin@2026`
- Check `https://aeronexus-backend.onrender.com/api/dashboard/status`
  → should show `"db_mode":"mongodb"`, `"llm_provider":"gemini"`

## Notes

- **Free tier sleeps** after ~15 min idle; first visit takes ~30-60s to wake.
- Seed data loads automatically on first backend start.
- To update the app later: `git push` — Render auto-redeploys.
