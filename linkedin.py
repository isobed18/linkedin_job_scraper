from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
import time
import csv
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv
import random
import argparse
import json
import os
import re
import random

load_dotenv()

# --- CONFIG LOADING ---
def load_config():
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "JOB_KEYWORD": "bilgisayar mühendisliği staj",
        "COUNTRIES": ["Turkey"],
        "DATE_POSTED": "any",
        "EXPERIENCE_LEVELS": ["1"],
        "WORKPLACE_TYPES": []
    }

# --- CLI ARGUMENTS ---
parser = argparse.ArgumentParser(description="LinkedIn Job Scraper CLI")
parser.add_argument("--keyword", type=str, help="Job keyword to search")
parser.add_argument("--countries", type=str, help="Countries (comma-separated)")
parser.add_argument("--date", type=str, help="Date posted (any, 24h, week, month)")
parser.add_argument("--experience", type=str, help="Experience levels (comma-separated, e.g. 1,2)")
parser.add_argument("--workplace", type=str, help="Workplace types (comma-separated, e.g. 1,2,3)")
args = parser.parse_args()

# --- INITIALIZE CONFIG ---
default_config = load_config()

JOB_KEYWORD = args.keyword if args.keyword else default_config.get("JOB_KEYWORD")
COUNTRIES = args.countries.split(",") if args.countries else default_config.get("COUNTRIES")
DATE_POSTED = args.date if args.date else default_config.get("DATE_POSTED")
EXPERIENCE_LEVELS = args.experience.split(",") if args.experience else default_config.get("EXPERIENCE_LEVELS")
WORKPLACE_TYPES = args.workplace.split(",") if args.workplace else default_config.get("WORKPLACE_TYPES")

# --- EMAIL ---
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")  # Google App Password
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")

# --- SCROLL ---
MAX_SCROLL_ATTEMPTS = 200
SCROLL_PAUSE = 5
DETAIL_PAUSE = 3

# --- SAFE FILENAMES ---
safe_keyword = JOB_KEYWORD.replace(" ", "_")
safe_exp = ",".join(EXPERIENCE_LEVELS).replace(",", "_") if EXPERIENCE_LEVELS else "all"
safe_workplace = ",".join(WORKPLACE_TYPES).replace(",", "_") if WORKPLACE_TYPES else "all"
safe_date = DATE_POSTED

# --- SETUP CHROME ---
options = Options()
# options.add_argument("--headless")  # Disabled for manual login visibility
options.add_argument("--start-maximized")

# PERSISTENT PROFILE SETUP (Bypass manual login):
# Creates a "chrome_profile" directory in the project folder and saves cookies.
profile_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chrome_profile")
options.add_argument(f"user-data-dir={profile_path}")

driver = webdriver.Chrome(options=options)

# --- LOGIN CHECK ---
print("🚀 Opening LinkedIn Feed...")
driver.get("https://www.linkedin.com/feed/")

# If the URL redirects to login/signup, the user is not authenticated
time.sleep(3)
if "login" in driver.current_url or "signup" in driver.current_url:
    print("⚠️ WARNING: You are not logged into LinkedIn!")
    print("⚠️ Please enter your credentials manually within the next 60 seconds.")
    time.sleep(60)
else:
    print("✅ Successfully logged in via cookies, skipping 60s wait.")
print("✅ Starting job searches...")


# --- HELPER FUNCTIONS ---
def build_linkedin_url(keyword, location, exp_levels, workplace_types, date_posted):
    exp_param = ",".join(exp_levels) if exp_levels else ""
    workplace_param = ",".join(workplace_types) if workplace_types else ""
    date_param = ""
    if date_posted == "24h": date_param = "r86400"
    elif date_posted == "week": date_param = "r604800"
    elif date_posted == "month": date_param = "r2592000"

    url = f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(keyword)}&location={quote_plus(location)}"
    if exp_param: url += f"&f_E={exp_param}"
    if workplace_param: url += f"&f_WT={workplace_param}"
    if date_param: url += f"&f_TPR={date_param}"
    url += "&position=1&pageNum=0"
    return url


def human_pause(min_s=1.5, max_s=4.0):
    """Anti-bot: random sleep interval."""
    time.sleep(random.uniform(min_s, max_s))


def scroll_page(driver):
    """Scrolls down the page to load all job postings.
    LinkedIn's new UI loads items via scrolling without a 'show-more' button initially.
    """
    attempt = 0
    last_height = driver.execute_script("return document.body.scrollHeight")
    while attempt < MAX_SCROLL_ATTEMPTS:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE)

        # Look for "Load more" button using aria-label or text content in the new UI
        try:
            load_more = driver.find_element(
                By.XPATH,
                "//button[contains(., 'Daha fazla') or contains(., 'Show more') or contains(., 'Load more')]"
            )
            if load_more.is_displayed() and load_more.is_enabled():
                driver.execute_script("arguments[0].click();", load_more)
                time.sleep(SCROLL_PAUSE)
        except Exception:
            pass

        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height
        attempt += 1

    print(f"✅ Scrolling complete ({attempt} attempts)")


def extract_job_id_from_href(href):
    """Extracts job ID from an anchor href.
    Tries the /jobs/view/XXXX format first, then currentJobId= parameter.
    """
    # Format 1: /jobs/view/1234567890/
    match = re.search(r"/jobs/view/(\d+)", href)
    if match:
        return match.group(1)
    # Format 2: currentJobId=1234567890
    match = re.search(r"currentJobId=(\d+)", href)
    if match:
        return match.group(1)
    return None


def parse_job_card(anchor_tag):
    """Extracts job title, company name, and location from an <a> tag."""
    job_title = "Unknown Job Title"
    company_name = "Unknown Company"
    location = "Unknown Location"

    # Job title: accessibility span (class d59ce7f6) or first meaningful text
    title_span = anchor_tag.find("span", class_="d59ce7f6")
    if title_span:
        job_title = title_span.get_text(strip=True)
        # Clean suffixes like "(Verified job)"
        job_title = re.sub(r"\s*\(Doğrulanmış iş ilanı\)\s*$", "", job_title).strip()
        job_title = re.sub(r"\s*\(Verified\)\s*$", "", job_title).strip()
    else:
        # Fallback: first meaningful string
        all_texts = [t for t in anchor_tag.stripped_strings if t not in ("•", "·", "")]
        if all_texts:
            job_title = all_texts[0]

    # Company name and location: p elements inside class bdf193f5
    info_div = anchor_tag.find("div", class_="bdf193f5")
    if info_div:
        info_texts = [p.get_text(strip=True) for p in info_div.find_all("p") if p.get_text(strip=True) not in ("•", "·", "")]
        if len(info_texts) >= 1:
            company_name = info_texts[0]
        if len(info_texts) >= 2:
            location = info_texts[1]
    else:
        # Fallback: guess company and location from all stripped strings
        all_texts = [t for t in anchor_tag.stripped_strings if t not in ("•", "·", "")]
        if len(all_texts) > 1:
            company_name = all_texts[1]
        if len(all_texts) > 2:
            location = all_texts[2]

    return job_title, company_name, location


def fetch_job_details(job_url, job_title=""):
    """Navigates to a single job posting page and extracts description and company details.
    Navigates in the same tab instead of opening new ones to reduce suspicion, then returns.
    """
    job_desc = ""
    company_desc = ""

    try:
        # Save previous URL
        previous_url = driver.current_url

        driver.get(job_url)
        human_pause(DETAIL_PAUSE, DETAIL_PAUSE + 2)

        # Wait for job content to load
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-sdui-component]"))
            )
        except Exception:
            pass

        detail_soup = BeautifulSoup(driver.page_source, "html.parser")

        # --- JOB DESCRIPTION ---
        # Method 1: Using data-sdui-component attribute (New UI)
        about_job_area = detail_soup.find(
            attrs={"data-sdui-component": "com.linkedin.sdui.generated.jobseeker.dsl.impl.aboutTheJob"}
        )
        if about_job_area:
            # Get actual text inside the expandable box
            text_box = about_job_area.find(attrs={"data-testid": "expandable-text-box"})
            if text_box:
                job_desc = text_box.get_text(separator="\n", strip=True)
            else:
                job_desc = about_job_area.get_text(separator="\n", strip=True)
        else:
            # Fallback 1: Direct find by data-testid
            text_box = detail_soup.find(attrs={"data-testid": "expandable-text-box"})
            if text_box:
                job_desc = text_box.get_text(separator="\n", strip=True)
            else:
                # Fallback 2: Legacy UI using id="job-details"
                content_area = detail_soup.find("div", {"id": "job-details"})
                if content_area:
                    job_desc = content_area.get_text(separator="\n", strip=True)
                else:
                    # Fallback 3: Core tags
                    main_area = detail_soup.find("main") or detail_soup.find("article")
                    job_desc = main_area.get_text(separator="\n", strip=True)[:3000] if main_area else "Text not found"

        # --- COMPANY DESCRIPTION ---
        about_company_area = detail_soup.find(
            attrs={"data-sdui-component": "com.linkedin.sdui.generated.employerbrand.dsl.impl.aboutTheCompany"}
        )
        if about_company_area:
            company_text_box = about_company_area.find(attrs={"data-testid": "expandable-text-box"})
            if company_text_box:
                company_desc = company_text_box.get_text(separator="\n", strip=True)
            else:
                company_desc = about_company_area.get_text(separator="\n", strip=True)

        print(f"  ✅ Extracted details: {job_title[:40]}")

        # Return to previous search page
        driver.get(previous_url)
        human_pause(2, 3.5)

    except Exception as e:
        print(f"  ⚠️ Error ({job_title[:30]}): {e}")
        try:
            driver.get(driver.current_url)
        except Exception:
            pass

    return job_desc, company_desc


def send_job_email(jobs, sender, receiver, password):
    if not jobs: return False
    jobs_html = ""
    for job in jobs:
        jobs_html += f"""
        <div style="margin:10px 0; padding:10px; border-left:4px solid #2557a7; background:#fff; border-radius:5px;">
            <strong>{job['job_title']}</strong><br>
            <em>{job['company_name']}</em> - {job['location']}<br>
            <a href="{job['job_url']}" target="_blank">🔗 View Job</a><br>
            <small>Country: {job['country']}</small>
        </div>
        """
    html_content = f"""
    <html><body>
    <h2>LinkedIn Jobs - {len(jobs)} found</h2>
    <p>Date: {datetime.now().strftime('%Y-%m-%d')}</p>
    {jobs_html}
    <p><em>Automated Scraper • {datetime.now().strftime('%Y-%m-%d %H:%M')}</em></p>
    </body></html>
    """
    try:
        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = receiver
        msg['Subject'] = f"{len(jobs)} New LinkedIn Jobs - {datetime.now().strftime('%Y-%m-%d')}"
        msg.attach(MIMEText(html_content, 'html'))
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(msg)
        print(f"✅ Email sent to {receiver}")
        return True
    except Exception as e:
        print("⚠️ Failed to send email:", e)
        return False


# --- MAIN SCRAPING LOOP ---
all_jobs = []

for country in COUNTRIES:
    print(f"\n=== Scraping LinkedIn Jobs for {country} ===")
    url = build_linkedin_url(JOB_KEYWORD, country, EXPERIENCE_LEVELS, WORKPLACE_TYPES, DATE_POSTED)
    print(f"🔗 URL: {url}")
    driver.get(url)
    human_pause(3, 5)
    scroll_page(driver)

    html = driver.page_source
    soup = BeautifulSoup(html, "html.parser")

    # ----------------------------------------------------------------
    # Find job cards: Identify <a> tags containing currentJobId= or /jobs/view/
    # Universal method compatible with both old and new LinkedIn UIs
    # ----------------------------------------------------------------
    job_links = soup.find_all("a", href=True)
    job_cards = {}  # job_id -> (anchor_tag, job_url)

    for a in job_links:
        href = a.get("href", "")
        job_id = extract_job_id_from_href(href)
        if job_id and job_id not in job_cards:
            clean_job_url = f"https://www.linkedin.com/jobs/view/{job_id}/"
            job_cards[job_id] = (a, clean_job_url)

    print(f"📋 Total {len(job_cards)} unique jobs found.")

    for idx, (job_id, (card, job_url)) in enumerate(job_cards.items()):
        job_title, company_name, location = parse_job_card(card)

        print(f"\n🔍 ({idx + 1}/{len(job_cards)}) {job_title} @ {company_name}")
        job_description, company_description = fetch_job_details(job_url, job_title=job_title)

        all_jobs.append({
            "country": country,
            "job_title": job_title,
            "company_name": company_name,
            "company_url": "",
            "location": location,
            "benefit": "",
            "posted": "",
            "company_description": company_description,
            "job_url": job_url,
            "job_description": job_description
        })

# --- SAVE TO CSV ---
if all_jobs:
    csv_file = f"linkedin_jobs_{safe_keyword}_{'_'.join([c.replace(' ', '') for c in COUNTRIES])}_{safe_exp}_{safe_workplace}_{safe_date}.csv"
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=all_jobs[0].keys())
        writer.writeheader()
        writer.writerows(all_jobs)
    print(f"\n📁 {len(all_jobs)} jobs saved to: {csv_file}")
else:
    print("\n⚠️ No jobs could be scraped.")

# --- SEND EMAIL ---
send_job_email(all_jobs, SENDER_EMAIL, RECEIVER_EMAIL, EMAIL_PASSWORD)

driver.quit()
