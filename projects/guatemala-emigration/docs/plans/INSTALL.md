# Install list for Hugo's one yes (stop S3)

Approving this list lets Claude Code, on this Mac, in projects/guatemala-emigration only:
1. Create .venv with /opt/anaconda3/bin/python3 (Python 3.14.6) and --system-site-packages, so the study keeps the
   packages and versions it runs on today: numpy 2.4.6, pandas 3.0.3, scikit-learn 1.9.0, scipy 1.18.0,
   statsmodels 0.14.6, duckdb 2.0.1, networkx 3.6.1, pyyaml 6.0.3, jsonschema 4.25.1, pypdfium2 (installed), R 4.4.2
   with mgcv 1.9.1.
2. Install only these packages, with their pinned dependencies, from requirements-extra.lock (hash-checked):
   - torch (PyTorch, for the reader network on Apple's GPU; M2 only, not Part 4): 2.15.0 has a wheel for this Python
     on Apple silicon (138.6 MB download)
   - pip-tools 7.7.0 (to write the lock with hashes)
   - bandit 1.9.4 and pip-audit 2.10.1 (code-audit)
   Already installed, so not on the list: jsonschema, pypdfium2 (it also reads the PDF text F1 needs), pyyaml.
   LightGBM is not installed: the Part 4 design uses scikit-learn instead (`docs/design-part4.md` §4).
3. R packages: renv is not installed, so versions are recorded here (R 4.4.2, mgcv 1.9.1); nothing is added to R.
4. In site/ (M8; the folder does not exist yet): npm ci of the site's package-lock.json (the Customer Behavior Lab
   stack plus d3-geo, d3-scale, d3-shape, topojson-client; mapshaper at build time), and Playwright's browser:
   `npx playwright install chromium`. The lock is shown in the M8 PR before it runs.
Nothing else is installed. No model is downloaded. A package not on this list needs a new yes.
Disk: about 0.15 GB to download (wheel sizes on PyPI, 2026-12-15); installed, torch unpacks to several times its
wheel, so plan for under 1 GB (an estimate; T-003 measures the real size after install). The disk has 1.2 TB free.

## Done (2026-12-15, after Hugo's yes)

- `.venv` is a link to `~/gtm-work/venv-guatemala` (outside iCloud-synced Documents; Hugo's rule for big files), made
  with `--system-site-packages`. `.gitignore` ignores both `.venv/` and the link `.venv`.
- `requirements-extra.lock`: 14 wheels with SHA-256 from pip's resolver report: the 4 approved packages and 10 pinned
  dependencies (cyclonedx-python-lib, license-expression, packageurl-python, py-serializable, boolean.py,
  CacheControl, pip 26.3.1 inside the venv only, pip_api, pip-requirements-parser, stevedore). Installed with
  `--require-hashes --no-deps` in 15 s. Measured size: 652 MB.
- The study's packages still load from `/opt/anaconda3` at the recorded versions; `pip check` is clean; PyTorch 2.15.0
  sees the Apple GPU (MPS).
- `.venv/bin/ruff` links to `/opt/anaconda3/bin/ruff` (0.15.1): ruff's launcher looks for its binary beside the
  venv's Python. Nothing installed for it.

## Added (2026-12-16, after Hugo's yes to option A of the M0 code-audit question)

- mypy 2.4.1, radon 6.0.1 and pytest-cov 7.1.0, with 6 pinned dependencies (ast_serialize, colorama, coverage,
  librt, mando, mypy_extensions), appended to `requirements-extra.lock` from pip's resolver report and installed with
  `--require-hashes --no-deps`. `pip check` is clean; numpy 2.4.6 and pandas 3.0.3 still load from `/opt/anaconda3`.
- `requirements-ci.txt` was renamed `requirements.txt`: the hashed lock CI installs, which code-audit's pip-audit
  reads.

## Added (2026-12-19, after Hugo's yes to the proposed site lock)

- Item 4 changed by Hugo's yes: `topojson-server` 3.0.1 and `topojson-simplify` 3.0.3 (ISC) replace mapshaper as the
  map build tool. mapshaper's lock added 211 packages and 3 native install steps for formats the site never reads.
- `npm ci` in `site/` from `site/package-lock.json` (SHA-256 `3fd9baef…d6ee`, reviewed by Hugo before the install):
  358 packages in 4 s, `ignore-scripts=true`, `npm audit` 0 vulnerabilities. Installed size 374 MB, kept out of iCloud
  in `site/.deps.nosync/node_modules` with `site/node_modules` a link to it (the folder must keep the name
  `node_modules`: Playwright compiles any file outside a `/node_modules/` path, which broke axe-core).
- The first copy lost most of its `.bin` links after it was renamed and moved (it had sat for about a minute as a
  plain `node_modules` in iCloud's folder), so it went to the Trash and the same lock was installed again with
  `site/scripts/install.sh`, which runs `npm ci` inside `site/.deps.nosync/` and links `site/node_modules` to it.
  Use that script, not `npm ci` in `site/`, which would put the packages back in iCloud.
- Playwright's Chromium was already in the shared cache (`~/Library/Caches/ms-playwright`); nothing downloaded.
- **Moved out of iCloud (2026-12-19).** `.nosync` did not keep the packages out of iCloud: the link was replaced by a
  folder of placeholders. `site/scripts/install.sh` now installs the same lock into `~/gtm-work/site-deps/` and links
  `site/node_modules` there. This replaces the two notes above about `site/.deps.nosync/`.

