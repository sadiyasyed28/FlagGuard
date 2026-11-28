# FlagGuard Web Demo — Render Deployment Guide

The FlagGuard web demo runs on `web-demo-mvp` as a **read-only simulated sandbox** using `DemoFlagsmithClient` (zero Flagsmith credentials, zero external Flagsmith API calls, no write endpoints).

## Local Run (Windows PowerShell)

```powershell
git checkout web-demo-mvp
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[web,dev]"
.\.venv\Scripts\uvicorn.exe app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser (or check `http://127.0.0.1:8000/api/health`).

## Deploy to Render (Blueprint via `render.yaml`)

1. Sign in to [Render](https://dashboard.render.com/) and authorize GitHub access for `sadiyasyed28/FlagGuard`.
2. Click **New +** → **Blueprint** (or **Web Service**).
3. Select repository `sadiyasyed28/FlagGuard` and branch `web-demo-mvp`.
4. Render will read `render.yaml`:
   - **Build Command:** `pip install -e ".[web]"`
   - **Start Command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
   - **Environment Variables:** None required (do **not** add `FLAGSMITH_API_KEY` or secrets).
5. Click **Apply** / **Create Web Service** and wait for the `/api/health` check to turn green.
