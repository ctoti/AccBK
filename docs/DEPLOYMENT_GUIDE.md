# Local Deployment Guide

## Prerequisites

- Python 3.10 or newer.
- A local browser.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

The SQLite database is created at `instance/accbk.sqlite` on first run.

## Security Checklist

- Change `SECRET_KEY` for real use.
- Change the default admin password immediately.
- Back up `instance/accbk.sqlite`.
- Restrict local file permissions.
- Use HTTPS, PostgreSQL, and production WSGI hosting before cloud deployment.

## Production-Style Local Run

```bash
export SECRET_KEY="replace-with-a-long-random-secret"
flask --app run:app run --host 127.0.0.1 --port 5000
```

