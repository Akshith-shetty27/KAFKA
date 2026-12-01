# Deploying KAFKA for free (demo)

A $0 setup for showing KAFKA to friends. Three free services, all signed in with your GitHub account:

```
friends ──HTTPS──▶ Vercel (the website) ──/api, /admin, /static──▶ Render (Django API) ──▶ Neon (PostgreSQL)
                                                                         └──────────────▶ Groq (AI)
```

Everyone uses the Vercel address only. Vercel forwards API calls to Render, so to the browser it's one site:
sign-in cookies work and no CORS setup is needed. (For a paid, always-on setup see `DEPLOYMENT.md`.)

**Free-tier limits to know**

- Render's free backend **sleeps after 15 minutes without visitors**. The next visit wakes it in up to a minute;
  KAFKA shows "Waking up KAFKA's server…" and retries by itself, so nobody sees an error.
- Neon's free database also pauses when idle and wakes in a second or two. It doesn't expire.
- Groq's free tier limits AI use per minute and per day (the interviewer's voice: 100 clips a day).
- On every redeploy Render clears its disk, so cached interviewer audio is regenerated as needed.

---

## 1. Database — Neon

1. Go to **neon.tech** → *Sign up* with GitHub.
2. Create a project: name `kafka`, Postgres 17 (or the default), region **AWS Asia Pacific (Singapore)**.
3. On the project dashboard, open **Connect**. Turn **Connection pooling off** (use the direct connection) and copy
   the connection string. It looks like
   `postgresql://user:password@ep-xxxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`.
   Keep it private — it contains the database password.

## 2. Backend — Render

1. Make sure everything is pushed to GitHub (`main`).
2. Go to **render.com** → *Sign up* with GitHub (no card needed for the free plan).
3. **New → Blueprint** → connect your GitHub account → pick the **KAFKA** repository. Render reads `render.yaml`
   and shows one service, **kafka-api** (free plan, Singapore).
4. It asks for three values:
   - `DATABASE_URL` — the Neon connection string from step 1.
   - `GROQ_API_KEY` — your Groq key (the same one as `GROQ_API_KEY` in `backend/.env`, or a new one from
     console.groq.com/keys).
   - `DJANGO_CSRF_TRUSTED_ORIGINS` — leave as `https://example.com` for now; you'll fix it in step 4.
5. Click **Apply**. The first build takes a few minutes: it installs packages, creates the tables and loads all
   1,160 questions. When it shows **Live**, open
   `https://<your-service>.onrender.com/api/v1/health/` — it should say `"status": "ok"`.
6. Note the service's address (Render adds a suffix when the name is taken, e.g. `kafka-api-htg6.onrender.com`).
   If it differs from the address in `frontend/vercel.json`, replace it there (three places), commit and push.

## 3. Website — Vercel

1. Go to **vercel.com** → *Sign up* with GitHub (Hobby plan, free).
2. **Add New → Project** → import the **KAFKA** repository.
3. Set **Root Directory** to `frontend`. Vercel detects Vite; `frontend/vercel.json` supplies the rest.
   No environment variables are needed.
4. Click **Deploy**. When it's done you get an address like `https://kafka-yourname.vercel.app`.

## 4. Connect the two

1. Back in Render → **kafka-api → Environment**, set `DJANGO_CSRF_TRUSTED_ORIGINS` to your Vercel address,
   e.g. `https://kafka-yourname.vercel.app` (no trailing slash). Save — Render redeploys.

## 5. Try it

1. Open the Vercel address. The first visit may show "Waking up KAFKA's server…" for up to a minute.
2. Create an account, solve a coding problem, open a SQL question, ask KAFKA something.
3. Share the Vercel address with your friends.

## Updating

Push to `main`: Vercel and Render both redeploy automatically. Render's build re-runs migrations and
re-loads the question bank (safe to repeat).

## Moving to a paid, always-on setup later

In Render, switch **kafka-api** to the Starter plan (about $7/month): no more sleeping. Nothing in the code changes.
