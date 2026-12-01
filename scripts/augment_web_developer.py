import pandas as pd
import random

random.seed(42)

# Load current dataset
df = pd.read_csv("resumes.csv")

web_resumes = [
    {
        "name": "Vikram Rao",
        "stack": "HTML5, CSS3, JavaScript, React, REST APIs",
        "project": "developed a responsive e-commerce website with product filtering, shopping cart functionality and API integration"
    },
    {
        "name": "Anjali Verma",
        "stack": "JavaScript, TypeScript, React, Node.js, Express",
        "project": "built a web-based task management application with authentication, dashboards and REST API integration"
    },
    {
        "name": "Rohan Kapoor",
        "stack": "HTML, CSS, JavaScript, Node.js, MongoDB",
        "project": "created a responsive business website with dynamic forms, backend integration and MongoDB data storage"
    },
    {
        "name": "Mehak Sharma",
        "stack": "HTML5, CSS3, JavaScript, Bootstrap, PHP, MySQL",
        "project": "developed a company portal with user registration, database integration and responsive pages"
    },
    {
        "name": "Arjun Mehta",
        "stack": "JavaScript, React, CSS, REST APIs, Git",
        "project": "implemented reusable web components and integrated third-party REST APIs for a customer dashboard"
    },
    {
        "name": "Ishaan Gupta",
        "stack": "HTML, CSS, JavaScript, PHP, MySQL",
        "project": "built and maintained web applications including authentication, CRUD operations and database-driven pages"
    },
    {
        "name": "Priya Nair",
        "stack": "React, JavaScript, TypeScript, HTML, CSS, Git",
        "project": "developed responsive single-page web applications and implemented reusable frontend components"
    },
    {
        "name": "Karan Singh",
        "stack": "JavaScript, Node.js, Express, MongoDB, HTML, CSS",
        "project": "developed web applications with REST API integration, form validation and database connectivity"
    },
    {
        "name": "Sneha Patel",
        "stack": "HTML5, CSS3, JavaScript, Bootstrap, Git",
        "project": "created responsive websites optimized for desktop and mobile browsers with accessible user interfaces"
    },
    {
        "name": "Rahul Bhat",
        "stack": "PHP, JavaScript, MySQL, HTML, CSS, Git",
        "project": "developed CMS-based websites and implemented database-backed features and administrative dashboards"
    },
    {
        "name": "Tanvi Joshi",
        "stack": "React, JavaScript, HTML, CSS, REST APIs",
        "project": "built a web dashboard consuming REST services and created responsive user interfaces for multiple screen sizes"
    },
    {
        "name": "Aditya Malhotra",
        "stack": "JavaScript, Node.js, Express, HTML, CSS, MongoDB",
        "project": "developed a web portal with user authentication, API endpoints and database integration"
    },
]

templates = [
    "Name: {name}. Role: Web Developer. Professional experienced in designing, developing and maintaining web applications. Technical skills include {stack}. Experienced in responsive web development, debugging, testing, Git version control and API integration. Project work included {project}. Education: Bachelor's degree in a relevant field. Strengths: problem solving, communication, teamwork and learning new technologies.",
    "Name: {name}. Role: Web Developer. Web development professional focused on building responsive and user-friendly websites and web applications. Technical skills include {stack}. Experienced in frontend implementation, backend integration, browser compatibility, debugging and deployment. Developed solutions where project work included {project}. Education: Bachelor's degree in a relevant field. Strengths: analytical thinking, teamwork, communication and problem solving.",
    "Name: {name}. Role: Web Developer. Experienced in web application development and implementation of business requirements. Technical skills include {stack}. Worked on responsive layouts, web APIs, database integration, testing and maintenance. Project work included {project}. Education: Bachelor's degree in a relevant field. Strengths: problem solving, collaboration, adaptability and delivering projects on schedule."
]

new_rows = []

# Create 60 diverse Web Developer examples
for i in range(60):
    item = web_resumes[i % len(web_resumes)]
    template = templates[i % len(templates)]

    resume = template.format(
        name=f"{item['name']} {i + 1}",
        stack=item["stack"],
        project=item["project"]
    )

    new_rows.append({
        "Category": "Web Developer",
        "Resume": resume
    })

new_df = pd.DataFrame(new_rows)

# Combine with existing data
combined = pd.concat([df, new_df], ignore_index=True)

# Remove exact duplicate rows
combined = combined.drop_duplicates(subset=["Category", "Resume"])

# Save augmented dataset
combined.to_csv("resumes_augmented.csv", index=False)

print("Original dataset:", len(df))
print("Added Web Developer samples:", len(new_df))
print("Final dataset:", len(combined))
print("Web Developer samples:", (combined["Category"] == "Web Developer").sum())
print("Categories:", combined["Category"].nunique())