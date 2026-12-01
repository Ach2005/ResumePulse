from job_api import get_jobs


print("Testing ResumePulse Job API...")
print()

jobs = get_jobs(limit=10)

print(f"Jobs found: {len(jobs)}")
print()

for job in jobs:
    print("-" * 70)
    print("Title:", job["title"])
    print("Company:", job["company"])
    print("Location:", job["location"])
    print("Role:", job["role_type"])
    print("Work Type:", job["work_type"])
    print("Salary:", job["salary"])
    print("Posted:", job["posted_at"])
    print("Apply:", job["apply_url"])
    print("Verification:", job["verify_status"])
    print("Scam Check:", job["scam_verdict"])