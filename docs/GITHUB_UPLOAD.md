# Uploading this repo to GitHub (with a live dashboard)

Three things are worth getting right when this repo goes to GitHub:

1. The **repository upload itself** — code, data, notebook, SQL, report PDFs.
2. **GitHub Pages** — which turns `dashboard/index.html` (the static twin) into a
   public link with zero hosting setup.
3. **Streamlit Community Cloud** — which hosts `streamlit_app.py` (the live app)
   for free, with no login to view. The submission form lists Streamlit as an
   accepted dashboard host, so this is the recommended **Live dashboard link**.

Both dashboards read the same committed pipeline cube and show identical numbers;
deploy the Streamlit app for the form, keep the static twin as a zero-setup fallback.
This guide covers all three, plus the ways it usually go wrong. It assumes a
Linux/macOS terminal; the same steps exist as buttons on github.com if you prefer
the browser.

## 0. Prerequisites (once)

- A GitHub account (github.com → Sign up).
- Git on your machine (`git --version` — any recent version).
- Optional but recommended: an SSH key or a Personal Access Token so you are not typing
  a password on every push (GitHub no longer accepts account passwords over HTTPS).
  GitHub → Settings → Developer settings → Personal access tokens → Generate new token,
  scope `repo`. Or `ssh-keygen -t ed25519` and add the public key under
  Settings → SSH and GPG keys.

## 1. Create the empty repository on GitHub

1. github.com → **+** (top right) → **New repository**.
2. Name: `zippto-night-owl` (the Pages URL is derived from this name, so keep it short).
3. Visibility: **Public** is required for free GitHub Pages on the `github.io` domain;
   Private also works but Pages then needs a paid plan. If the data must stay
   private, choose Private and use a Pages alternative (see §8) — but note the
   dataset here is a public competition dataset, so Public is fine.
4. Do **not** tick “Add a README / .gitignore / license” — this repo already has both.
5. **Create repository**. GitHub shows the push commands; they are the same as §3.

## 2. Prepare the local copy

If you received this project as a zip, unzip it. From the repo root:

```bash
cd zippto-night-owl        # the folder containing README.md
ls                         # should show: README.md data/ sql/ scripts/ dashboard/
                            #             report/ work/ zippto_analysis.ipynb
                            #             requirements.txt .gitignore docs/
```

Nothing needs to be built before pushing — every deliverable in `report/`,
`dashboard/` and `work/` is already generated and committed-ready.

## 3. Push it (command line)

Run from the repo root (the folder that contains `README.md`):

```bash
git init -b main                       # one-time; -b main avoids the old master name
git add .
git commit -m "Zippto Night Owl: full analysis (report, memo, dashboard, SQL, notebook)"
git remote add origin https://github.com/<your-user>/zippto-night-owl.git
git push -u origin main
```

On first push with HTTPS, GitHub asks for credentials — supply your username and the
**token** (not your password). With SSH the remote is
`git@github.com:<your-user>/zippto-night-owl.git` instead.

After the push, `https://github.com/<your-user>/zippto-night-owl` shows the code.
This step is identical when uploading through GitHub Desktop: Add Existing Repository
→ point it at this folder → Publish.

## 4. What actually gets committed

`git add .` respects the repo `.gitignore`, which excludes `__pycache__/`,
`.ipynb_checkpoints/`, and three large CSVs that are cheaply reproducible from
`scripts/pipeline.py` (`work/clean_orders.csv`, `work/clean_delivered.csv`,
`work/cube.csv`). Everything else goes up:

- `data/` (38 MB, dominated by `orders.csv` 36 MB) — well under the 100 MB
  per-file hard limit and the ~1 GB practical repo budget, so it commits as-is.
- `report/*.pdf`, `dashboard/index.html`, `work/` — committed **generated** files,
  on purpose: judges open the link and read the PDFs; they should not have to
  regenerate anything.
- `zippto_analysis.ipynb` — already executed, outputs embedded.

Keep that convention afterwards: generated deliverables are committed, raw
intermediates are ignored. Never `git add` a file over 100 MB
(see §6 if one appears).

## 5. Turn on GitHub Pages (the public dashboard link)

The dashboard is a single self-contained `dashboard/index.html` (no build step,
no CDN, works offline). Pages serves it as-is.

1. On the repo page: **Settings** → **Pages** (left sidebar, under “Code and automation”).
2. **Build and deployment** → Source: **Deploy from a branch**.
   - Branch: `main`, folder: `/(root)` → the *whole repository* is published.
3. **Save**. A green banner shows the URL; first build takes 1–5 minutes
   (**Actions** tab → “pages-build-deployment” → green check when live).

The dashboard then answers at:

```
https://<your-user>.github.io/zippto-night-owl/dashboard/
```

Rules that matter for `github.io` URLs — read before debugging anything:

- The URL is lowercase `<user>.github.io/<repo>/`, **with** a trailing slash on
  `dashboard/`. Without the trailing slash the browser may redirect and drop it.
- Pages is case-sensitive: `…/Dashboard/` (capital D) is a 404.
- Why `/ (root)` and not `/docs`: the Pages site is the whole repo — that also
  publishes `report/*.pdf`, so the report itself gets a direct public link, e.g.
  `https://<your-user>.github.io/zippto-night-owl/report/zippto_night_owl_report.pdf`
  — handy for sharing the PDF without a download.
- Custom domain: optional, skip unless you own one (Settings → Pages → Custom
  domain).

### If the dashboard 404s

- Wait out the build (Actions tab), then hard-refresh — the URL responds 404 until
  the first deployment finishes, even if the file is in the tree.
- Recheck the URL pieces: lowercase user and repo, `dashboard/` lowercase with
  trailing slash, `main` branch published from `/ (root)`.
- Confirm `git ls-files | grep dashboard` lists `dashboard/index.html` — if not,
  the push missed it: `git add dashboard && git commit -m "dashboard" && git push`.
- Still nothing: Settings → Pages → re-Save (that requeues a build), or push an
  empty commit: `git commit --allow-empty -m "pages" && git push`.

## 5b. Deploy the live Streamlit app (Streamlit Community Cloud)

The interactive app (`streamlit_app.py`) runs on Streamlit's free tier — public
URL, no viewer login, no card. One deployment, ~5 minutes:

1. Push the repo to GitHub first (§3) — Cloud deploys *from* GitHub.
2. Go to **share.streamlit.com** → sign in with the **same GitHub account**.
3. **New app** → “I already have an app” → pick the repo `zippto-night-owl`.
4. Main file path: `streamlit_app.py` (it is at the repo root). App URL slug:
   `zippto-night-owl` for a clean, recognizable link.
5. **Deploy**. First build pulls `requirements.txt` (pandas, streamlit,
   pyarrow), then serves the app. The app reads
   `work/dashboard_cube.parquet` (6.7 MB, committed) — no database, no
   pipeline re-run, cold start in a few seconds.

The public link looks like `https://<app-name>.streamlit.app`. Test it in an
incognito window: the form requires that it opens **without a login**.

### If the app errors on Cloud

- **Missing file**: the app needs `work/dashboard_cube.parquet` and
  `work/metrics.json` committed — `git ls-files | grep -E "cube|metrics"`.
- **Version pin**: Cloud installs from `requirements.txt`; keep
  `streamlit>=1.49` and `pyarrow>=26.0` there.
- **Slow first load**: after a Cloud rebuild, the parquet is downloaded once
  and cached (`@st.cache_data`); navigation afterwards is instant.
- **Right sidebar**: ⋮ → Settings → turn off “reader access requests” style
  prompts; Community Cloud apps are public by default — leave them so.
- Community Cloud apps sleep after inactivity; the first click after a pause
  wakes them (~10 s). That is fine for judging.

## 6. Common git problems and their fixes

**“rejected — remote work that you do not have locally”** (a README was created on
GitHub at step 1.4 despite the advice, or a second machine pushed):

```bash
git pull --rebase origin main && git push
```

**A file over 100 MB** (`orders.csv` would only cross this if it grew ~3×). Track it
with Git LFS instead of committing it raw:

```bash
git lfs install
git lfs track "data/orders.csv"
git commit .gitattributes -m "lfs: track orders.csv"
git add data/orders.csv && git commit -m "data" && git push
```

**Wrong account or token expired (403 on push)**: `git remote set-url origin
git@github.com:<your-user>/zippto-night-owl.git` (SSH), or mint a new token.

**“Tell me who you are” on first commit**:

```bash
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"
```

**Committed something that should be ignored** (e.g. `work/cube.csv` before the
ignore rule): after adding it to `.gitignore`, also
`git rm --cached work/cube.csv && git commit -m "untrack cube"`.

## 7. After the first push — housekeeping that pays off

- **Pin the repo** (About → Pin to profile) and fill the About box: topic tags
  `data-analysis`, `duckdb`, `experiment-analysis`; a one-line description; the
  Pages URL as **Website**. Judges and recruiters land on this page first.
- **Tag a release**: `git tag v1.1 -m "v1.1" && git push --tags` → Releases →
  the report PDF as a binary attachment. Stable links survive later pushes.
- **Update the README** once: replace the `<user>` placeholders in the Pages URL
  (the dashboard row in the Deliverables table) with the real account name after
  Pages is live.
- **License**: the analysis code is yours to license (MIT is the usual choice);
  keep `data/` under the competition’s terms — add a short LICENSE file when
  the competition rules say which.

## 8. If Pages is not an option (no public repo, paid-tier restrictions)

The dashboard is a standalone file — any static host works: drag the
`dashboard/index.html` file onto Netlify Drop, or push the repo to Render /
Cloudflare Pages with build command none and publish directory `/`. Same rule
everywhere: the URL must end in `/dashboard/` only if the file stays inside the
`dashboard/` folder; hosting `index.html` at a root puts it at the site root.

## 9. One-shot checklist

```
[ ] repo created on github.com (no auto-README)
[ ] git init -b main; add .; commit; remote add; push -u origin main
[ ] files visible on github.com (spot-check data/orders.csv and report/*.pdf)
[ ] Settings → Pages → main / (root) → Save
[ ] <user>.github.io/zippto-night-owl/dashboard/ loads (trailing slash, lowercase)
[ ] share.streamlit.com → New app → zippto-night-owl / streamlit_app.py → Deploy
[ ] <app>.streamlit.app opens in incognito with no login (this is the form's
    “Live dashboard link”)
[ ] report PDF link works: …/report/zippto_night_owl_report.pdf
[ ] README Deliverables table updated with the real <user> URLs
[ ] About box, topics, Website link, optional v1.1 release tag
```
