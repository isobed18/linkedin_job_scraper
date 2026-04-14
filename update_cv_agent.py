import os
import sys
import json
import requests

try:
    import pypdf
except ImportError:
    print("❌ 'pypdf' library is missing.")
    print("Please run: pip install pypdf")
    sys.exit(1)


def read_pdf(file_path):
    text = ""
    try:
        reader = pypdf.PdfReader(file_path)
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        print(f"❌ PDF reading error: {e}")
        sys.exit(1)


def generate_cv_json(cv_text):
    # Model Name: Use OLLAMA_MODEL from .env or default to qwen2.5:14b
    import os
    from dotenv import load_dotenv
    load_dotenv()
    target_model = os.getenv("OLLAMA_MODEL", "qwen2.5:14b")
    
    print(f"🤖 Agent is running... Ollama ({target_model}) is analyzing the CV...")
    
    # Expected JSON schema (used as a draft/template for the model)
    json_schema = {
      "name": "Full Name",
      "title": "Career Title / Profession",
      "university": "University Name",
      "year": "Graduation / Class Year",
      "gpa": "GPA",
      "languages": ["Language 1", "Language 2"],
      "skills": {
        "programming": ["..."],
        "frameworks": ["..."],
        "tools": ["..."],
        "databases": ["..."],
        "ai_ml": ["..."],
        "other": ["..."]
      },
      "interests": ["Interest 1", "Interest 2"],
      "preferred_locations": ["Remote", "Hybrid", "Location 1"],
      "preferred_worktype": ["Internship", "Part-time", "Full-time"],
      "availability": "Availability details",
      "email": "Email address",
      "linkedin": "LinkedIn URL",
      "github": "Github URL",
      "experience": [
        {
          "role": "Role / Title",
          "duration": "Duration",
          "description": "Experience description"
        }
      ],
      "projects": [
        {
          "name": "Project Name",
          "tech": ["Technology 1"],
          "description": "Description"
        }
      ],
      "certifications": ["Certification 1"],
      "notes": "Short summary about the candidate if available"
    }

    system_prompt = (
        "You are an HR and Data Extraction expert. I will provide you with raw text parsed from a PDF CV. "
        "Task: Extract all relevant information from the CV and return it STRICTLY using the FOLLOWING JSON "
        "format. Do not include any conversational text or markdown code blocks (like ```json). "
        "Leave unknown fields empty or use basic placeholders like 'Unknown' / [] / {}.\n\n"
        f"Expected JSON Structure:\n{json.dumps(json_schema, indent=2, ensure_ascii=False)}"
    )

    payload = {
        "model": target_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the CV Text:\n\n{cv_text}"}
        ],
        "stream": False,
        "format": "json"
    }

    try:
        url = "http://localhost:11434/api/chat"
        res = requests.post(url, json=payload, timeout=300)
        res.raise_for_status()
        reply_content = res.json()["message"]["content"]
        
        # Clean potential Markdown formatting injected by the model
        cleaned = reply_content.replace("```json\n", "").replace("```\n", "").replace("```", "").strip()
        parsed = json.loads(cleaned)
        return parsed
    except Exception as e:
        print(f"❌ LLM or Parsing Error: {e}")
        sys.exit(1)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 update_cv_agent.py <cv_file.pdf>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    
    if not os.path.exists(pdf_path):
        print(f"❌ File not found: {pdf_path}")
        sys.exit(1)

    print(f"📄 Reading PDF: {pdf_path}...")
    cv_raw_text = read_pdf(pdf_path)

    if not cv_raw_text.strip():
        print("❌ ERROR: Could not extract text from PDF (it might be image-based).")
        sys.exit(1)

    print("✅ PDF read successfully. Starting analysis...")
    new_cv_json = generate_cv_json(cv_raw_text)

    out_file = "cv_profile.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(new_cv_json, f, ensure_ascii=False, indent=2)

    print(f"\n🎉 SUCCESS! A new and updated '{out_file}' has been generated based on your CV.")


if __name__ == "__main__":
    main()
