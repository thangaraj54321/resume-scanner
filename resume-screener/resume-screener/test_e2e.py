import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_module

app = app_module.app
app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False

client = app.test_client()

def csrf_token():
    with client.session_transaction() as sess:
        return sess.get("csrf")

def add_csrf(data):
    d = dict(data)
    d["csrf"] = csrf_token()
    return d

# 1. Register recruiter
r = client.post("/login", data=dict(email="recruiter@test.com", password="Password12!",
                                    role="recruiter", action="register"),
                follow_redirects=True)
assert r.status_code == 200, r.status_code
print("recruiter registered")

# 2. Register candidate
r = client.post("/login", data=dict(email="candidate@test.com", password="Password12!",
                                    role="candidate", action="register"),
                follow_redirects=True)
assert r.status_code == 200, r.status_code
print("candidate registered")

# 3. Log in recruiter, post a job
client.post("/login", data=dict(email="recruiter@test.com", password="Password12!",
                                action="login"), follow_redirects=True)
r = client.post("/", data=dict(title="Backend Engineer",
                               description="We need python, django, sql, aws, docker, git, rest api experience."),
                follow_redirects=True)
assert r.status_code == 200
print("job posted")

# find job id
home = client.get("/").get_data(as_text=True)
import re
m = re.search(r'/jobs/(\d+)', home)
assert m, "no job link found"
job_id = int(m.group(1))
print("job id:", job_id)

# 4. Log in candidate, upload DOCX resume
client.post("/login", data=dict(email="candidate@test.com", password="Password12!",
                                action="login"), follow_redirects=True)
with open("test_resume.docx", "rb") as f:
    r = client.post(f"/jobs/{job_id}", data=dict(resume=(f, "test_resume.docx")),
                    follow_redirects=True)
assert r.status_code == 200
body = r.get_data(as_text=True)
assert "Resume submitted" in body, body
print("DOCX resume submitted")
assert "matched" in body.lower() or "Matched" in body

# 5. Log back in as recruiter, view ranking
client.post("/login", data=dict(email="recruiter@test.com", password="Password12!",
                                action="login"), follow_redirects=True)
r = client.get(f"/jobs/{job_id}")
assert r.status_code == 200
body = r.get_data(as_text=True)
assert "candidate@test.com" in body
print("recruiter sees ranked candidate")
print("RANKING PAGE:\n", body[:1500])

print("\nALL TESTS PASSED")
