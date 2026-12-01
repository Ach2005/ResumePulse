import pandas as pd
import random

random.seed(42)

df = pd.read_csv("resumes.csv")

new_rows = []

# ---------------------------------------------------------
# MODERN WEB DEVELOPER EXAMPLES
# ---------------------------------------------------------

web_profiles = [
    ("React and JavaScript", "React, JavaScript, HTML5, CSS3, TypeScript, Git",
     "built responsive single-page web applications and reusable UI components"),

    ("Node.js Web", "JavaScript, Node.js, Express, HTML, CSS, MongoDB, REST APIs",
     "developed web applications with REST API integration and database connectivity"),

    ("Frontend Web", "HTML5, CSS3, JavaScript, React, Bootstrap, Git",
     "implemented responsive websites, browser-compatible interfaces and interactive web pages"),

    ("TypeScript Web", "TypeScript, JavaScript, React, HTML, CSS, REST APIs",
     "developed scalable web interfaces and integrated frontend applications with REST services"),

    ("Ecommerce Web", "HTML, CSS, JavaScript, React, Node.js, MongoDB",
     "developed an ecommerce web application with product pages, filtering, authentication and API integration"),

    ("Web UI", "HTML5, CSS3, JavaScript, Bootstrap, Git",
     "created responsive user interfaces and optimized websites for desktop and mobile browsers"),

    ("Web Application", "JavaScript, React, Node.js, Express, MongoDB",
     "developed full web applications with frontend components, backend integration and database operations"),

    ("CMS Web", "PHP, HTML, CSS, JavaScript, MySQL, Bootstrap",
     "developed and maintained CMS-based websites and database-driven web pages"),

    ("Responsive Web", "HTML5, CSS3, JavaScript, React, Git",
     "created responsive websites with reusable components, form validation and cross-browser support"),

    ("API Web", "JavaScript, React, Node.js, REST APIs, Git",
     "built web interfaces that consumed REST APIs and displayed dynamic application data"),
]

web_templates = [
    "Name: {name}. Role: Web Developer. Professional experienced in {focus} web development. Technical skills include {skills}. Experienced in responsive design, browser compatibility, frontend implementation, debugging, Git and web application development. Project work included {project}. Education: Bachelor's degree in a relevant field. Strengths: problem solving, teamwork and communication.",

    "Name: {name}. Role: Web Developer. Experienced in designing and developing websites and web applications using {skills}. Worked on {project}. Strong knowledge of HTML, CSS, JavaScript and modern web development practices. Experienced in testing, debugging, API integration and maintaining web applications. Education: Bachelor's degree in a relevant field.",

    "Name: {name}. Role: Web Developer. Web application professional specializing in {focus}. Technical skills include {skills}. Developed {project}. Experience includes responsive layouts, frontend development, web APIs, browser testing and version control. Education: Bachelor's degree in a relevant field. Strengths: analytical thinking, collaboration and problem solving."
]

web_names = [
    "Vikram Rao", "Anjali Verma", "Rohan Kapoor", "Mehak Sharma",
    "Arjun Mehta", "Ishaan Gupta", "Priya Nair", "Karan Singh",
    "Sneha Patel", "Tanvi Joshi", "Aditya Malhotra", "Pooja Bhat",
    "Rahul Verma", "Simran Kapoor", "Nikhil Sharma", "Aditi Singh",
    "Manav Gupta", "Kavya Rao", "Sahil Mehta", "Neha Bhat"
]

for i in range(60):
    focus, skills, project = web_profiles[i % len(web_profiles)]
    template = web_templates[i % len(web_templates)]
    name = web_names[i % len(web_names)]

    resume = template.format(
        name=f"{name} {i + 1}",
        focus=focus,
        skills=skills,
        project=project
    )

    new_rows.append({
        "Category": "Web Developer",
        "Resume": resume
    })


# ---------------------------------------------------------
# STRONG PYTHON DEVELOPER EXAMPLES
# ---------------------------------------------------------

python_profiles = [
    ("Python backend", "Python, Flask, Django, REST APIs, SQL, Git",
     "developed Python backend services and REST APIs using Flask and Django"),

    ("Python automation", "Python, Selenium, Pandas, SQL, Git",
     "created Python automation scripts for data processing and workflow automation"),

    ("FastAPI", "Python, FastAPI, REST APIs, PostgreSQL, Git",
     "developed backend APIs using Python and FastAPI with PostgreSQL"),

    ("Python data", "Python, Pandas, NumPy, SQL, Flask",
     "built Python applications for data processing and backend services"),

    ("Django", "Python, Django, REST Framework, PostgreSQL, Git",
     "developed Django web applications and REST APIs with database integration"),

    ("Python services", "Python, Flask, SQL, Docker, REST APIs",
     "implemented Python microservices and backend APIs for business applications"),
]

python_templates = [
    "Name: {name}. Role: Python Developer. Professional specializing in Python-based software development. Technical skills include {skills}. Project work included {project}. Experienced in writing Python code, developing backend services, testing, debugging and maintaining software applications. Education: Bachelor's degree in a relevant field.",

    "Name: {name}. Role: Python Developer. Experienced in building software applications primarily using Python. Skills include {skills}. Developed solutions where project work included {project}. Strong experience with Python programming, backend development, APIs, debugging and version control. Education: Bachelor's degree in a relevant field.",

    "Name: {name}. Role: Python Developer. Python software professional with experience in {focus}. Technical skills include {skills}. Worked on {project}. Experienced in Python programming, backend services, database integration and software testing. Education: Bachelor's degree in a relevant field."
]

python_names = [
    "Aman Sharma", "Ravi Mehta", "Kunal Singh", "Deepak Rao",
    "Varun Gupta", "Mohit Kapoor", "Saurabh Nair", "Akash Verma",
    "Harsh Patel", "Yash Bhat", "Nitin Joshi", "Abhishek Singh"
]

for i in range(40):
    focus, skills, project = python_profiles[i % len(python_profiles)]
    template = python_templates[i % len(python_templates)]
    name = python_names[i % len(python_names)]

    resume = template.format(
        name=f"{name} {i + 1}",
        focus=focus,
        skills=skills,
        project=project
    )

    new_rows.append({
        "Category": "Python Developer",
        "Resume": resume
    })


# ---------------------------------------------------------
# CREATE EXPERIMENTAL DATASET
# ---------------------------------------------------------

new_df = pd.DataFrame(new_rows)

combined = pd.concat([df, new_df], ignore_index=True)

combined = combined.drop_duplicates(
    subset=["Category", "Resume"]
)

combined.to_csv(
    "resumes_experiment_v2.csv",
    index=False
)

print("=" * 60)
print("EXPERIMENT 2 DATASET")
print("=" * 60)

print(f"Original resumes: {len(df)}")
print(f"Added resumes: {len(new_df)}")
print(f"Final resumes: {len(combined)}")
print(f"Categories: {combined['Category'].nunique()}")

print("\nRelevant categories:")
print(
    combined["Category"]
    .value_counts()
    .loc[["Web Developer", "Python Developer", "React Developer",
          "Backend Developer", "Frontend Developer"]]
)

print("\nSaved as: resumes_experiment_v2.csv")