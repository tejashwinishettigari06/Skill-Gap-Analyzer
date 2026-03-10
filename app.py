import os
from flask import Flask, render_template, request
import PyPDF2
import pandas as pd


# ==============================
# Load job skills dataset
# ==============================

def load_job_skills():

    df = pd.read_csv("job_skills_dataset.csv")

    job_skills = {}

    for index, row in df.iterrows():

        role = row["job_role"].lower().strip()

        skills = [skill.strip().lower() for skill in row["skills"].split(",")]

        job_skills[role] = skills

    return job_skills


JOB_SKILLS = load_job_skills()


# ==============================
# Initialize Flask
# ==============================

app = Flask(__name__)

UPLOAD_FOLDER = "resumes"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ==============================
# Extract text from PDF
# ==============================

def extract_text_from_pdf(pdf_path):

    text = ""

    try:

        with open(pdf_path, "rb") as file:

            reader = PyPDF2.PdfReader(file)

            for page in reader.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text.lower()

    except Exception as e:

        print("PDF read error:", e)

    return text


# ==============================
# Extract skills from resume text
# ==============================

def extract_skills(resume_text):

    found_skills = set()

    all_skills = set()

    for skills in JOB_SKILLS.values():

        all_skills.update(skills)

    for skill in all_skills:

        if skill in resume_text:
            found_skills.add(skill)

    return found_skills


# ==============================
# Career recommendation function
# ==============================

def recommend_careers(user_skills_set, job_skills_dataset):

    recommendations = []

    for role, skills in job_skills_dataset.items():

        skills_set = set(skills)

        matched = user_skills_set.intersection(skills_set)

        if len(skills_set) == 0:
            percentage = 0
        else:
            percentage = int((len(matched) / len(skills_set)) * 100)

        recommendations.append((role, percentage))

    recommendations.sort(key=lambda x: x[1], reverse=True)

    return recommendations[:5]


# ==============================
# Routes
# ==============================

@app.route("/")
def home():

    return render_template("home.html")


@app.route("/dashboard")
def dashboard():

    job_roles = list(JOB_SKILLS.keys())

    job_roles.sort()

    return render_template("dashboard.html", job_roles=job_roles)


# ==============================
# Analyze Resume
# ==============================

@app.route("/analyze", methods=["POST"])
def analyze():

    # Get job role
    job_role = request.form["job_role"].lower().strip()

    # Get uploaded file
    uploaded_file = request.files["resume"]

    if uploaded_file.filename == "":
        return "No file uploaded"

    # Save file
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], uploaded_file.filename)

    uploaded_file.save(file_path)

    # Extract text
    resume_text = extract_text_from_pdf(file_path)

    # Extract skills
    resume_skills = extract_skills(resume_text)

    # Convert to set
    user_skills_set = set(resume_skills)

    # Get required skills
    required_skills = set(JOB_SKILLS.get(job_role, []))

    # Match skills
    matched_skills = user_skills_set.intersection(required_skills)

    missing_skills = required_skills - user_skills_set

    # Calculate match percentage
    if len(required_skills) == 0:
        match_percentage = 0
    else:
        match_percentage = (len(matched_skills) / len(required_skills)) * 100

    match_percentage = round(match_percentage, 2)

    # Career recommendations
    recommendations = recommend_careers(user_skills_set, JOB_SKILLS)

    # Debug prints
    print("Resume Skills:", user_skills_set)
    print("Required Skills:", required_skills)
    print("Matched Skills:", matched_skills)
    print("Missing Skills:", missing_skills)
    print("Match Percentage:", match_percentage)
    print("Recommendations:", recommendations)

    return render_template(

        "result.html",

        job_role=job_role,

        match_percentage=int(match_percentage),

        matched_skills=list(matched_skills),

        missing_skills=list(missing_skills),

        recommendations=recommendations

    )


# ==============================
# Run server
# ==============================

if __name__ == "__main__":

    app.run(debug=True)