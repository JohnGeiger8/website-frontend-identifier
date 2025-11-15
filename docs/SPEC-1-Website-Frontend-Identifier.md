# SPEC-1-Exploratory AI/ML Web App

## Background

You are a software engineer aiming to build a small-but-real web application to explore AI/ML techniques end-to-end. Beyond the model itself, you want a disciplined engineering approach:

- Public GitHub repository from day one with a clean, documented structure.
- Reproducible experiments, tracked metrics, and stored artifacts to compare models.
- Lightweight note-taking and decision logs as you iterate.
- Deployed web app (public) that demonstrates the model and collects feedback.
- Post-completion write-up for Medium/LinkedIn summarizing design choices, results, and lessons learned.

**Assumptions (to confirm):**

- Initial scope is a focused MVP that can be completed solo within ~4–6 weeks of part-time work.
- Preference for a modern, widely used stack to simplify deployment and hiring contractors later.
- **Low-cost first:** prefer free/always-free tiers and small instances; static front-end hosting; minimal GPU reliance.
- **Stack inclination:** **Python + PyTorch** for ML, **Angular** for the front end, simple REST/JSON API, managed Postgres (or SQLite for MVP) for persistence, and MLflow or lightweight alternatives for experiment tracking.
- Primary objective is learning and portfolio value; secondary objective is modest real-world utility.

**Open Questions:**

1. What concrete problem will the MVP solve (e.g., text classification/search, small recommender, tabular prediction, image labeling, or time-series forecast)?
2. Any platform constraints or preferences for deployment (e.g., Vercel, Fly.io, Render, AWS/GCP/Azure), and for experiment tracking (e.g., MLflow, Weights & Biases, or local-only)?

###  MVP Concept

1. **Screenshot-to-Tech Stack Detector**
   - **What:** Upload an app/site screenshot; model predicts likely frontend framework/CSS lib/icons.
   - **Approach:** Zero/low-shot CLIP-style embeddings + shallow classifier or few-shot fine-tune.
   - **Why unique:** Fun, dev-centric; not overdone.
   - **Effort:** Low-medium. **Hosting:** CPU-only feasible.

**Goal:** MVP web app that predicts likely frontend tech stack from a single uploaded screenshot and explains the prediction. Optimized for *low cost* and *quick delivery*.

### MoSCoW

**Must have**

- Upload a single image (PNG/JPG) ≤ 5 MB; basic validation.
- Multi-label classification over an initial label set (frameworks & UI kits); return Top-3 with confidences.
- CPU-only inference on a small PyTorch model (e.g., CLIP-like embeddings + shallow classifier).
- Basic explainability: show supporting cues (OCR’d words, detected UI patterns) that influenced labels.
- Simple Angular SPA consuming a REST API.
- Experiment tracking (runs, params, metrics) and artifact storage (models) using MLflow (local backend ok for MVP).
- Versioned dataset (screenshots + labels) tracked in Git LFS/DVC.
- Persist predictions & feedback ("thumbs-up/down" + correct labels) to SQLite (upgradeable to Postgres).
- Public GitHub repo with README, quickstart, and reproducibility script (`make run`, `make train`).
- Basic CI (lint/test) and CD to a low-cost host; p95 inference latency target ≤ 1.5 s on shared CPU.
- Cost ceiling: **≤ $10/month** in steady state for hosting/storage (excluding your personal dev machine).

**Should have**

- Batch upload for labeling (drag-drop 5–20 images).
- In-app labeling UI with hotkeys to create/curate the training set.
- Calibration step (temperature scaling) and metrics dashboard (accuracy@1/3, F1-macro, ECE, p95 latency).
- Basic auth for labeling/admin; public demo endpoint for single screenshots.

**Could have**

- Dataset augmentation (blur/crop/scale) and weak labeling from OCR keywords.
- Model card describing data, metrics, and ethical considerations.
- Export/import datasets as ZIP; prebuilt CLI.
- Optional browser extension to grab screenshots.

**Won’t have (MVP)**

- Full website screenshot crawling, GPU training in prod, or real-time video classification.
- Detection of backend stacks; focus is *front-end visual/UI tech* only.

### Evaluation

- Primary: accuracy@1 and @3, F1-macro across labels.
- Secondary: calibration (ECE), latency (p50/p95), robustness to scale/blur.
- Human-in-the-loop: measure agreement rate between model and reviewer labels.

## Method

### Data Acquisition & Labeling Plan (MVP)

**Goal:** Get to ~200–300 labeled screenshots *without* manual one-by-one work.

**S1 — Synthetic & Template Screens (≈50–120 imgs)**

- Use open-source template repos and docs that can be run locally and freely screenshotted:
  - **Angular** official examples; **React** (Create React App + popular templates), **Vue**/ **Svelte** starter templates.
  - UI libraries’ example pages: **Tailwind** (component galleries), **Bootstrap** examples, **Material UI**, **Ant Design**, **Chakra UI** docs pages.
- Automate snapshots with a headless browser (Playwright) across multiple viewports (sm/md/lg) and themes.

**S2 — Storybook Harvest (≈40–80 imgs)**

- Many libraries ship Storybook sites. Launch locally (or use their public docs) and screenshot component states via Playwright.

**S3 — Weak Labels via Heuristics (fast)**

- Run **Wappalyzer (CLI/py)** on URLs before capture to obtain a candidate tech stack (weak labels).
- OCR page text (Tesseract) for framework keywords (e.g., “ng-”, “chakra-ui”, “MuiButton-root”).
- Use weak labels to pre-fill; you only verify/correct inside the app.

**S4 — Public Showcase Pages (≈50–100 imgs)**

- Use framework showcase directories ("built with …" galleries). Rate-limit requests; snapshot landing pages only.
- Keep a CSV of origin URL + heuristic labels + license/allowlist decision.

**S5 — In-App Feedback Loop (ongoing)**

- The public demo accepts one screenshot; ask users to confirm/correct Top-3 predictions to grow the dataset.

**Labeling Workflow**

- Angular admin UI lists unverified items with suggested labels from S3. Keyboard-first hotkeys to confirm Top-1 or adjust. Target **<10 seconds** per image.

**Licensing & Ethics**

- Prefer OSS templates and docs you run locally.
- For public sites: store a raster screenshot + URL only; exclude PII; respect robots.txt; provide takedown option.

**Storage & Versioning**

- Raw images in `data/raw/` (Git LFS). Cleaned/cropped in `data/processed/`. DVC runs define the pipeline. MLflow tracks runs & artifacts.

**PlantUML – Data Ingestion (MVP)**

```plantuml
@startuml
start
:Seed URL list (templates, docs, showcases);
:Playwright crawler (rate-limited);
:Snapshot at breakpoints (sm/md/lg);
fork
  :Run Wappalyzer on URL; -> (Weak labels);
fork again
  :OCR screenshot for keywords; -> (Weak cues);
end fork
:Persist {image, url, weak_labels, cues} to SQLite;
:Admin labeling UI -> verify/correct labels;
:Export versioned dataset (DVC);
stop
@enduml
```

**Modeling Approach (CPU-only)**
- Feature extractor: pre-trained CLIP-like vision encoder (e.g., ViT-B/16) or MobileNetV3; frozen weights.
- Head: shallow multi-label classifier (Sigmoid); threshold tuned via validation.
- Aux features: bag-of-cues from OCR tokens and simple UI layout features (button density, navbar patterns) concatenated to the head.
- Training: BCEWithLogitsLoss, class-balanced sampling; light augmentations (resize, center crop, blur, jpeg).
- Calibration: temperature scaling post-hoc.

**Serving Architecture (low-cost)**
- Angular SPA (static hosting) → FastAPI backend → SQLite (preds/feedback) + filesystem/LFS (images).
- Inference process loads the frozen encoder once; p95 ≤ 1.5s on shared CPU.

**PlantUML - High-Level Components**
```plantuml
@startuml
skinparam componentStyle rectangle
[Angular SPA] --> [FastAPI Service]
[FastAPI Service] --> [Inference Module (PyTorch)]
[FastAPI Service] --> [SQLite]
[FastAPI Service] --> [Artifact Store (models, LFS)]
[Admin UI] --> [FastAPI Service]
@enduml
```

## Implementation 
1) Repository Scaffold
```
repo/
├─ app/                    # Angular SPA
├─ api/                    # FastAPI service (PyTorch inference)
│  ├─ main.py
│  ├─ routers/
│  ├─ services/           # inference, ocr, cues, wappalyzer adapters
│  ├─ models/             # torch heads, calibration
│  ├─ store/              # sqlite, schema.sql, dao
│  ├─ artifacts/          # packaged model (encoder+head), label_map.json
│  └─ tests/
├─ data/
│  ├─ raw/                # Git LFS
│  └─ processed/
├─ tools/                 # Playwright/Wappalyzer/Tesseract utilities
│  ├─ crawl_playwright.py
│  ├─ run_wappalyzer.js
│  ├─ ocr_tesseract.py
│  └─ seed_urls.csv
├─ ml/
│  ├─ train.py
│  ├─ dataset.py
│  ├─ calibrate.py
│  ├─ evaluate.py
│  └─ export_package.py
├─ dvc.yaml
├─ requirements.txt       # backend/ML
├─ package.json           # dev deps for wappalyzer script (if used)
├─ Makefile
├─ .gitattributes         # LFS patterns (e.g., data/**.png)
├─ .github/workflows/ci.yml
└─ README.md
```
