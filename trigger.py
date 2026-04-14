"""
Flask API triggered by n8n via HTTP.
/status       → Returns service status and python path info (debug)
/run-scraper  → Starts the scraper in the background
/jobs         → Returns jobs from the latest CSV as JSON
/new-jobs     → Compares against seen_jobs.json, returns only new jobs, and updates seen_jobs

NOTE: This service MUST be run on the host (WSL), not inside Docker.
This is because linkedin.py requires Selenium + Chrome and X11 display sharing.
To start: cd /path/to/linkedin_noban && venv/bin/python3 trigger.py
"""

from flask import Flask, jsonify, request
import subprocess
import sys
import os
import re
import csv
import json
import glob

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SEEN_JOBS_FILE = os.path.join(BASE_DIR, "seen_jobs.json")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")


def get_python_path():
    """
    Dynamically find the Python executable.
    Tries the project's venv first, if not found, falls back to the current executable.
    """
    venv_python = os.path.join(BASE_DIR, "venv", "bin", "python3")
    if os.path.isfile(venv_python):
        return venv_python
    return sys.executable


def get_latest_csv():
    """Find the most recent CSV file."""
    csvs = glob.glob(os.path.join(BASE_DIR, "linkedin_jobs_*.csv"))
    if not csvs:
        return None
    return max(csvs, key=os.path.getmtime)


def read_jobs_from_csv(csv_path):
    """Read CSV and return a list of dictionaries."""
    jobs = []
    try:
        with open(csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                jobs.append(dict(row))
    except Exception as e:
        print(f"CSV read error: {e}")
    return jobs


def load_seen_ids():
    try:
        with open(SEEN_JOBS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(data.get("seen_job_ids", []))
    except Exception:
        return set()


def save_seen_ids(seen_ids):
    with open(SEEN_JOBS_FILE, "w", encoding="utf-8") as f:
        json.dump({"seen_job_ids": list(seen_ids)}, f, ensure_ascii=False, indent=2)


# ────────────────────────────────────────────────────────────
# ROUTES
# ────────────────────────────────────────────────────────────

@app.route("/status")
def status():
    """Returns service status and path info - for debugging."""
    python_path = get_python_path()
    csv_path = get_latest_csv()
    return jsonify({
        "status": "ok",
        "base_dir": BASE_DIR,
        "python_path": python_path,
        "python_exists": os.path.isfile(python_path),
        "latest_csv": os.path.basename(csv_path) if csv_path else None,
        "seen_jobs_file": SEEN_JOBS_FILE,
        "config_file": CONFIG_FILE,
    })


@app.route("/get-config")
def get_config():
    """Returns the current configuration from config.json."""
    try:
        if os.path.isfile(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                return jsonify(config)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"error": "Config file not found"}), 404


@app.route("/update-config", methods=["POST"])
def update_config():
    """Updates config.json with new values."""
    new_data = request.json
    if not new_data:
        return jsonify({"status": "error", "message": "No JSON data provided"}), 400

    try:
        # Load existing config to merge (optional, but safer)
        current_config = {}
        if os.path.isfile(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                current_config = json.load(f)

        # Update values
        current_config.update(new_data)

        # Save back
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(current_config, f, ensure_ascii=False, indent=2)

        return jsonify({"status": "success", "message": "Configuration updated!", "config": current_config})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/run-scraper")
def run_scraper():
    """Starts the scraper in the background."""
    script_path = os.path.join(BASE_DIR, "linkedin.py")
    python_path = get_python_path()

    if not os.path.isfile(python_path):
        return jsonify({
            "status": "error",
            "message": f"Python not found: {python_path}"
        }), 500

    if not os.path.isfile(script_path):
        return jsonify({
            "status": "error",
            "message": f"linkedin.py not found: {script_path}"
        }), 500

    try:
        # Copy current environment variables (including DISPLAY)
        env = os.environ.copy()

        # If DISPLAY is missing, try WSL default
        if "DISPLAY" not in env:
            env["DISPLAY"] = ":0"

        # Build arguments from query params if provided
        cmd = [python_path, script_path]
        if request.args.get("keyword"):
            cmd.extend(["--keyword", request.args.get("keyword")])
        if request.args.get("countries"):
            cmd.extend(["--countries", request.args.get("countries")])
        if request.args.get("date"):
            cmd.extend(["--date", request.args.get("date")])
        if request.args.get("experience"):
            cmd.extend(["--experience", request.args.get("experience")])
        if request.args.get("workplace"):
            cmd.extend(["--workplace", request.args.get("workplace")])

        proc = subprocess.Popen(
            cmd,
            cwd=BASE_DIR,
            env=env,
            # Do not use start_new_session=True — it breaks the DISPLAY env inheritance.
        )
        return jsonify({
            "status": "success",
            "message": "Scraper initialized!",
            "pid": proc.pid,
            "python": python_path,
            "script": script_path,
            "command": " ".join(cmd),
            "display": env.get("DISPLAY", "None")
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


def get_cv_data():
    """Reads cv_profile.json content. Returns a fallback message if it fails."""
    cv_path = os.path.join(BASE_DIR, "cv_profile.json")
    try:
        if os.path.isfile(cv_path):
            with open(cv_path, "r", encoding="utf-8") as f:
                return f.read()
    except Exception as e:
        print(f"CV read error: {e}")
    return "CV data not found."


@app.route("/jobs")
def get_all_jobs():
    """Returns all jobs from the latest CSV along with CV data."""
    csv_path = get_latest_csv()
    if not csv_path:
        return jsonify({"error": "CSV not found", "jobs": [], "cv_data": ""})
    jobs = read_jobs_from_csv(csv_path)
    cv_data = get_cv_data()
    return jsonify({
        "source_file": os.path.basename(csv_path),
        "total": len(jobs),
        "cv_data": cv_data,
        "jobs": jobs
    })


@app.route("/new-jobs")
def get_new_jobs():
    """Returns previously unseen jobs, CV data, and updates seen_jobs.json."""
    csv_path = get_latest_csv()
    if not csv_path:
        return jsonify({"error": "CSV not found", "new_count": 0, "new_jobs": [], "cv_data": ""})

    jobs = read_jobs_from_csv(csv_path)
    seen_ids = load_seen_ids()
    cv_data = get_cv_data()

    new_jobs = []
    for job in jobs:
        job_url = job.get("job_url", "")
        match = re.search(r"/jobs/view/(\d+)", job_url)
        job_id = match.group(1) if match else job_url

        if job_id and job_id not in seen_ids:
            new_jobs.append(job)
            seen_ids.add(job_id)

    save_seen_ids(seen_ids)

    return jsonify({
        "source_file": os.path.basename(csv_path),
        "total_in_csv": len(jobs),
        "new_count": len(new_jobs),
        "cv_data": cv_data,
        "new_jobs": new_jobs
    })


if __name__ == "__main__":
    print(f"🐍 Python: {get_python_path()}")
    print(f"📁 Base dir: {BASE_DIR}")
    app.run(host="0.0.0.0", port=8000, debug=False)
