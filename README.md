# Cloud Arena — Full-Stack Arcade Game on AWS EC2, S3 & Android

A mobile-first endless arcade runner (**Cloud Arena**) built with **Python Flask**, **HTML5 Canvas**, **User Authentication**, **SQLite3 / Amazon RDS**, and **Amazon S3 match replay archiving**, deployed over HTTPS on **AWS EC2** and packaged as an Android application for **Indus Appstore (PhonePe)** and **Uptodown**.

- **Live Game:** https://duckdns.org
- **Global Leaderboard API:** https://duckdns.org

## Architecture Overview

```text
Android App (.apk) / Web Browser
        │
        ▼  HTTPS (Let's Encrypt SSL + Digital Asset Links)
DuckDNS (cloudarena2026.duckdns.org) ──▶ AWS Elastic IP
        │
        ▼
Nginx Reverse Proxy ──▶ Gunicorn (systemd) ──▶ Python Flask Backend
                                                   ├── SQLite3 / Amazon RDS (Auth & Leaderboard)
                                                   └── Amazon S3 via IAM Role (JSON Match Replays)
```

## Key Features
- **Player Authentication:** Secure Gamer Tag registration and hashed password login (`werkzeug.security`).
- **Interactive HTML5 Canvas Gameplay:** Touch and keyboard arcade runner with dynamic speed scaling.
- **Automated S3 Replay Archiving:** Uploads match telemetry (`replays/<gamer_tag>_<timestamp>.json`) to **Amazon S3** via `boto3` using a keyless **EC2 IAM Role**.
- **Global Top 10 Leaderboard:** Real-time high-score tracking via `/api/score` and `/api/leaderboard`.
