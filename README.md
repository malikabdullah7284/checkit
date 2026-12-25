# Checkit

**Checkit — Your cameras, checked. Always.**

![Python](https://img.shields.io/badge/Python-3-blue)
![Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![Tests](https://img.shields.io/badge/tests-38%20passing-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

![Checkit dashboard](docs/screenshots/dashboard.png)

**It watches the watchers.** Checkit is a camera health monitoring system that checks every CCTV camera automatically,
every few seconds, and alerts the owner the moment a camera goes offline, gets
covered, freezes, turns blurry, or becomes too dark or too bright.

Built by **Malik Muhammad Abdullah** — BS Computer Science student at the
University of Agriculture Faisalabad, Pakistan, and Computer Vision Data
Annotator working with CCTV datasets.

---

## The problem

A shop, warehouse, or wedding hall has 10–50 CCTV cameras. Nobody watches them
all day. One camera goes offline, one gets covered by a box, one becomes blurry
or dark — and the owner finds out only **after** a theft or incident, when the
recording turns out to be useless.

Hiring a person to watch screens costs PKR 35,000–50,000/month, works 8–12 hours,
and still cannot watch 20 cameras at once. This software runs 24/7, checks every
camera every few seconds, never sleeps, and runs on a normal office computer —
no GPU needed.

## Demo

**[Watch the demo video](docs/checkit-demo-final.mp4)**

The dashboard starts with a realistic mix — healthy, covered, blurry and
too-dark cameras. Click **Cover** on any card and Checkit turns it red and
records an alert within seconds; click **Healthy** and the recovery is
recorded too.

![Checkit alert — Entrance camera covered](docs/screenshots/alert.png)

## What Version 1 does

- Monitors **6 simulated cameras** (Entrance, Cash Counter, Warehouse Aisle,
  Parking, Office, Back Door) with live grayscale thumbnails
- Runs **5 health checks** on every camera, every 2 seconds:
  offline, covered, frozen, blurry, too dark / too bright
- **Live dashboard**: green / yellow / red status cards, problem type,
  "problem since" time, and check scores (brightness, detail, sharpness)
- **Simulate buttons** on every card — cover, freeze, blur, darken, or take a
  camera offline and watch the dashboard react in seconds
- **Auto demo mode**: one camera changes scene every 25 seconds so the
  dashboard visibly updates on its own (toggle in the top bar)
- **History**: every status change is saved to SQLite with its timestamp —
  "Warehouse Aisle was covered from 2:15 PM to 3:40 PM"
- **JSON API**: `/api/health`, `/api/cameras`, `/api/history`,
  `POST /api/simulate`, `POST /api/demo`

## How the checks work — no annotations, no training

These checks are **measured with math, not learned by a model**. That is why
there is no dataset, no labelling, and no GPU. A blurry image is blurry
everywhere; the physics of images does not change between shops.

| Check | Idea | Signal |
|---|---|---|
| **Offline** | Camera gives no frame at all | frame is `None` |
| **Too dark / bright** | Average pixel brightness | near 0 = dark, near 255 = washed out |
| **Covered** | A covered lens sees an almost flat image | neighbour-pixel detail + value spread near zero |
| **Frozen** | Compare this frame with the previous frame | average pixel change ≈ 0 |
| **Blurry** | Laplacian sharpness score (variance) | sharp edges score high, smeared edges score low |

Checks run in a fixed order — offline → brightness → covered → frozen → blurry —
because a covered lens is also technically "frozen" and "blurry", but the
correct diagnosis is **covered**.

## Quick start

Requirements: **Python 3 only.** Zero external dependencies — nothing to
`pip install`, no virtual environment needed.

```bash
py app.py
```

Then open **http://localhost:8000** in your browser.

Try the demo:

1. Notice the starting mix: Entrance and Cash Counter healthy (green),
   Warehouse Aisle covered (red), Parking blurry (yellow), Back Door too dark (yellow).
2. Click **Cover** on the Entrance card — it turns red within seconds and an
   alert appears in the history.
3. Click **Healthy** — it recovers and the recovery is recorded too.
4. Click **Offline** on any card — thumbnail becomes "No signal".
5. Leave **Auto demo** on and watch statuses change by themselves.

Run the self-test any time:

```bash
py smoke_test.py
```

38 checks covering all 5 health checks, the registry, the monitor,
SQLite history, and the HTTP API.

> Port already in use? Start on another port: `PORT=8001 py app.py`
> (on Windows PowerShell: `$env:PORT=8001; py app.py`).

## Architecture

```
Camera source (simulated now, RTSP later)
        |
        v
5 health checks  ->  Monitor (background, every few seconds)
        |                     |
        v                     v
SQLite history          JSON API  ->  Live dashboard
```

Each layer has one job, so new features (real cameras, WhatsApp alerts,
multi-shop accounts) plug in without rewriting the detection engine.

## Project structure

One file per feature, in reading order:

```
checkit/  (project folder)
├── app.py                  Entry point only — starts monitor + server
├── config.py               All settings: port, interval, thresholds
├── checks/
│   ├── offline.py          No frame = offline
│   ├── brightness.py       Mean brightness = too dark / too bright
│   ├── covered.py          Detail + spread = covered lens
│   ├── frozen.py           Frame difference = stuck video
│   └── blur.py             Laplacian variance = sharpness
├── simulator.py            Simulated cameras + synthetic scenes
├── cameras.py              Camera registry + 6 demo cameras
├── database.py             SQLite status-change history
├── monitor.py              Background checker thread + demo mode
├── routes.py               HTTP routing + JSON API only
├── static/
│   ├── dashboard.html      Dashboard page
│   ├── style.css           Clean professional styling
│   └── dashboard.js        Live refresh, thumbnails, simulate buttons
├── docs/screenshots/       Dashboard screenshots
├── smoke_test.py           38-check self-test
├── LICENSE                 MIT
└── README.md
```

A frame is represented as a list of rows of ints 0–255 (grayscale).
The same check functions will work unchanged on real camera frames later —
only the frame source changes.

## Roadmap

- **Version 2 — real cameras:** RTSP support (Hikvision / Dahua / Uniview),
  auto-reconnect, sub-stream handling, webcam source; WhatsApp + email alerts
  with anti-spam rules (alert once on failure, once on recovery);
  auto-restart watchdog for true 24/7 running
- **Version 3 — commercial:** login accounts, multi-shop / multi-location
  support, cloud status (health data + snapshots only, not full video),
  weekly uptime reports, encrypted camera credentials
- **Later:** camera-moved / tamper detection with a pre-trained model,
  installer + Urdu/English setup guide, per-camera licensing and payments

## Why I built this

I annotate CCTV datasets daily. I kept seeing offline, frozen, and covered
cameras that owners never noticed — footage that would be useless exactly when
it was needed most. So I built a monitor that watches the watchers:
lightweight math checks, a clear dashboard, and an alert history an owner can
actually act on.

## Author

**Malik Muhammad Abdullah**
BS Computer Science, University of Agriculture Faisalabad
Computer Vision Data Annotator · AI automation builder
GitHub: [malikabdullah7284](https://github.com/malikabdullah7284) · LinkedIn: [malik-abdullahawan](https://www.linkedin.com/in/malik-abdullahawan)
