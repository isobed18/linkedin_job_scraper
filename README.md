# LinkedIn Job Automation Pipeline 🚀

This repository automates the task of scraping LinkedIn job postings, analyzing them natively via a local LLM (Ollama), and sending detailed actionable alerts directly to Telegram. It creates a robust, fully automated job application pipeline.
## 📺 Demo Video

[![LinkedIn Job Scraper Demo](https://img.youtube.com/vi/wYfv8mUC_YY/0.jpg)](https://www.youtube.com/watch?v=wYfv8mUC_YY)

*Watch the end-to-end automation: Custom Scraping → AI Analysis (Ollama) → Telegram Notification.*
## Features
- **Headless-Resilient Scraping**: Uses a persistent Chrome profile on your host machine to sidestep LinkedIn's login captchas.
- **Agentic CV Parsing**: Reads your PDF CV and automatically structures it into a uniform JSON schema using a local LLM agent.
- **Smart Filtering**: Evaluates each job dynamically against your CV, providing Match Scores (0-100), reasons, and explicitly detecting missing skills.
- **Cold Email Generation**: Generates 150-word targeted cold emails automatically for matching jobs.
- **Telegram Bot Control**: Fully controllable via Telegram. Send `/approve_<jobId>` to immediately refine and dispatch a final cold email iteration.

## Prerequisites
1. **WSL (Windows Subsystem for Linux) / Ubuntu** natively hosting the files.
2. **Python 3.10+**
3. **Docker & Docker Compose** (for n8n).
4. **Ollama** installed locally with the `qwen2.5:14b` model pulled (`ollama run qwen2.5:14b`).

## Quick Setup

1. **Clone the repository, create a virtual environment, and install dependencies:**
   ```bash
   git clone https://github.com/isobed18/linkedin_job_scraper.git
   cd linkedin_job_scraper
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure Environment:**
   Create a `.env` file in the root directory:
   ```env
   SENDER_EMAIL=your_email@gmail.com        # (OPTIONAL - Will be used later for Easy Apply Phase)
   EMAIL_PASSWORD=your_app_password         # (OPTIONAL)
   RECEIVER_EMAIL=your_receive_email@gmail.com # (OPTIONAL)
   TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather
   TELEGRAM_CHAT_ID=your_chat_id
   OLLAMA_MODEL=qwen2.5:14b                 # Target Ollama model
   ```
   *Tip: Run `python3 get_chat_id.py` if you don't know your chat ID! Note: Email configurations are currently optional because direct applicant emails are rarely in the job description. Real integrations will be built during the upcoming Easy Apply/LinkedIn messaging phase.*

3. **Update Your CV:**
   Drop your latest CV (`.pdf`) into the directory and run the CV Agent:
   ```bash
   python3 update_cv_agent.py your_cv.pdf
   ```
   > **⚠️ IMPORTANT:** Because PDF parsing can sometimes fail or miss complex layouts, **always manually check and fix the generated `cv_profile.json`** after running this script for the first time!

4. **Start the Pipeline:**
   ```bash
   chmod +x start.sh
   ./start.sh
   ```
   *If this is the first time running the scraper, manually run `python3 linkedin.py` once to log in and save your session cookies.*

5. **Initialize n8n:**
   Go to `http://localhost:5678`, set up your account, and import `n8n_workflow_en.json`.

---
*Created by Ishak Yorganci*
