# AI Resume Screener
Run:
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000

SQLite is used by default. For MySQL, create a database named `screener` and set:
    DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost/screener
Set SECRET_KEY to a long random value to keep logins across restarts.

Score = 70% skill match + 30% TF-IDF text similarity (similarity only if the job lists no known skill).
Add skills in the SKILLS list in scorer.py.
