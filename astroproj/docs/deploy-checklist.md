# Deploy checklist: rebrand, contrast fixes, route fixes, error pages

For the commits since `d2db19b` (rebrand `4f9236e`, contrast `4177d49`, four 500 fixes `72a7bd4`, 404/500 pages
`d9498cf`, this checklist and the decisions log). One new database migration: **`core.0023_kundali_profile`**
(adds the kundali profile fields, e.g. marital status). No new environment variables.

The site runs on Railway (`railway.json`):

- **build** runs `python manage.py collectstatic --noinput`
- **pre-deploy** runs `python manage.py release`, which runs `migrate`, `createcachetable` and `compile_translations`
- **start** runs gunicorn

So a normal deploy already migrates and collects static files. The steps below say what to run by hand and what to
check, in order. Commands that start with `railway` use the Railway CLI from this folder (`railway link` once).

## 1. Back up the database

The production database is the Railway Postgres service (`DATABASE_URL`).

```
railway run --service <web service> sh -c 'pg_dump --format=custom --no-owner "$DATABASE_URL"' > backup-2026-11-30.dump
```

- Check the file is not empty: `ls -l backup-2026-11-30.dump`, which should be several MB.
- Keep it outside the repository. Restore, if ever needed: `pg_restore --clean --no-owner -d "$DATABASE_URL" backup-2026-11-30.dump`
- Also, or instead: Railway dashboard → Postgres service → Backups → "Create backup".

## 2. Pull and push the code

On the machine that deploys:

```
git checkout main
git pull                       # if deploying from another clone
git log --oneline -6           # the commits listed above should be at the top
git push origin main           # Railway builds and deploys main
```

If the Railway service deploys from the CLI instead of GitHub, run `railway up`.

## 3. Migrate (includes core.0023_kundali_profile)

This runs automatically in the pre-deploy step (`python manage.py release`). Check it in the deploy log:
`Applying core.0023_kundali_profile... OK`. If the pre-deploy step failed, or to run it by hand:

```
railway run python manage.py migrate --noinput
railway run python manage.py showmigrations core | tail -3      # 0023 must show [X]
```

## 4. Collect static files

This runs automatically in the build step. It is required: pages use `{% static %}` with hashed file names, so the
new logo, icons and CSS (static/brand, static/icons, static/css/pages.css) are not served until it has run. In the
build log, look for `... static files copied ..., ... post-processed`. By hand, if needed:

```
railway run python manage.py collectstatic --noinput
```

## 5. Restart

Railway restarts the web service when the deploy finishes. To restart by hand: dashboard → web service →
Deployments → latest → "Restart" (or `railway redeploy`). The daily cron service (`railway.cron.json`, runs
`python manage.py daily`) picks up the new code on its next run. Nothing to restart there.

## 6. Confirm on the live site

Use a private window, then your own account.

1. **Logged-in kundali page:** sign in, open **My Kundalis**, open one kundali. The page loads (no 500), the chart
   draws, the Sade Sati table shows, and the top bar shows the new logo on cream with the maroon nav below.
   Also open `/my-kundalis/<that id>/`: it should land on `/kundali/<that id>/`.
2. **Create a new kundali:** **Create Kundali** → fill name, date, time, place (pick a suggestion) → submit. It
   saves and opens the new kundali page. This is the step that uses the new 0023 columns.
3. Quick checks:
   - `/this-page-does-not-exist/` shows the branded 404 page (English and Hindi, three links).
   - `/auspicious-yogas/stats/` is now a 404 (removed on purpose).
   - The browser tab shows the elephant favicon. A hard refresh may be needed.
   - On a phone, the top bar is one line: logo, हिन्दी, Login, Register.
   - Share a page link in WhatsApp: the preview shows the new 1200 × 630 image.

If a step fails and the code has to go back, migration 0023 must go back first. It adds three NOT NULL columns
(`has_children`, `marital_status`, `occupation`) with no database default, so the old code could no longer
create kundalis. In order:

```
railway run python manage.py migrate core 0022 --noinput     # drops the three new columns (and their answers)
```

Then Railway dashboard → Deployments → the deployment before this one → "Redeploy". Restore the step-1 backup
only if data itself went wrong.
