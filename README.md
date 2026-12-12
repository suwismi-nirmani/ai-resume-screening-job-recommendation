# CareerMatch AI – AI Resume Screening and Job Recommendation System

# University final year project, Group 06.

""""CareerMatch AI analyses a candidate's resume (PDF or TXT), extracts the text and skills, and compares the resume with every active job using TF-IDF, cosine similarity and skill matching. It then ranks the jobs and explains each score. Recruiters can post jobs, screen applicants' resumes against those jobs and manage applications."""

** Final Match Score = 0.60 × Text Similarity + 0.40 × Skill Match **

Match label (decided by the final score only): Strong Match 55% or more, Good Match 40% or more, Partial Match 20% or more, Low Match below 20%.

--Team--

1) I.S. Nirmani - Project Lead & Backend - feature/backend
2) K.D.W. De Silva - Frontend - feature/frontend
3) R.D.P. Rajapaksha -	AI & NLP - feature/ai-nlp
4) R.D.H.N. Weerarathna - Quality Assurance - feature/qa-testing

--Features--

**Candidates

Sign up and log in (passwords hashed with PBKDF2).
Upload a resume (PDF or TXT, maximum 5 MB) with validation and text extraction.
Automatic skill extraction, then review and correct the detected skills.
Ranked job recommendations with:
a match score and label;
a score breakdown;
matched and missing skills;
reasons for the score.
Job details, saved jobs, apply (with an optional cover letter), and application history with status.
Profile (education, experience and skills), settings, and help & support.
Browse jobs by category.

**Recruiters
Post, edit, deactivate and reactivate jobs.
Screen the resume of a candidate who applied, against the job they applied for.
View applicants ranked by match score, and set their status (Under Review, Shortlisted or Rejected).

--Tech stack--
Layer	         Technology
Frontend	     React 19, React Router 6, Vite, react-icons
Backend	         Python 3.11+, FastAPI, Uvicorn
AI / NLP	     scikit-learn (TfidfVectorizer, cosine_similarity), rule-based skill extraction
Database	     SQLite (backend/data/app.db, created automatically, not committed)
Testing	         pytest, FastAPI TestClient, GitHub Actions

--How to run--

You need Python 3.11+, Node.js 20+ and Git. Open two terminals in VS Code.

**Terminal 1: backend

cd backend
python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
python -m app.seed --reset        # first time only: creates the database and demo data
uvicorn app.main:app --reload

API: http://127.0.0.1:8000
API documentation (Swagger): http://127.0.0.1:8000/docs

**Terminal 2: frontend

cd frontend
npm install
npm run dev

# Open http://localhost:5173. Vite forwards /api requests to the backend.

__Demo accounts__

Role	    Email	                    Password
Candidate	candidate@careermatch.demo	Demo@123
Recruiter	recruiter@careermatch.demo	Demo@123

The login page has Candidate demo and Recruiter demo buttons that fill these in.

**Tests and evaluation

cd backend
python -m pytest                  # 167 automated tests
python -m evaluation.evaluate     # recommendation metrics and label accuracy

--Recommendation quality--

12 labelled synthetic resumes × 30 sample jobs (samples/evaluation/):

K	Precision@K	   Recall@K	   F1@K	   Top-K accuracy
1	100.00%	       38.89%	   55.28%	100.00%
3	72.22%	       81.94%	   75.40%	100.00%
5	51.67%	       95.14%	   65.94%	100.00%

Label accuracy
Label	       Relevant jobs	Not relevant jobs	Precision
Strong Match	21	               0	            100%
Good Match	    3	               4	            43%
Partial Match	9              	   26	            26%
Low Match	    0	               297	            0%



