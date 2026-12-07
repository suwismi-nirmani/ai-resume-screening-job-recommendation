CareerMatch AI – Supervisor Feedback Testing Report

Tester: Member 4 – Quality Assurance, Security and Deployment Developer
Testing Date: 07 December 2026
Project: CareerMatch AI – AI Resume Screening and Job Recommendation System

1. Testing Objective

The objective of this testing was to verify the corrections made based on supervisor feedback.

The testing covered:

1. Candidate privacy and recruiter access restrictions.
2. Consistency of skills used in job recommendations and recruiter screening.
3. Accuracy of extracted resume skills.
4. Accuracy of match scores and match labels.
5. Regression testing of the affected functionalities.

2. Test Environment

- Application: CareerMatch AI
- User roles: Candidate and Recruiter
- Testing method: Manual UI testing
- Test date: 07 December 2026
- Job used for screening: Junior Software Engineer
- Company: Tech Solution (Pvt) Ltd

3. Test Results

3.1 Candidate Privacy Testing

Test SF-01 – Recruiter Applicants Page

- Expected Result: Recruiters should only see candidates who applied for their jobs.
- Actual Result: The Applicants page displayed Test Candidate QA, who applied for Junior Software Engineer. The unrelated candidate account did not appear.
- Status: PASS

Test SF-02 – Recruiter Resume Screening Access

- Expected Result: Recruiters should only access resumes they uploaded and resumes belonging to candidates who applied for their jobs.
- Actual Result: The resume dropdown displayed two recruiter-uploaded resumes and the resume of the candidate who applied for Junior Software Engineer. The unrelated candidate's resume was not displayed.
- Status: PASS

Privacy Testing Conclusion: The tested recruiter pages respected the expected candidate visibility restrictions. These UI checks do not establish that every backend API endpoint has been independently verified.

3.2 Skill Information Consistency Testing

Test SI-01 – Candidate Job Recommendation and Recruiter Screening

- Expected Result: Candidate job recommendations and recruiter screening should use consistent skill information and matching results.
- Actual Result: For the Junior Software Engineer job, both candidate recommendations and recruiter screening displayed:
  - Final match score: 53.42%
  - Match label: Good Match
  - Text similarity: 22.37%
  - Skill match: 100%
  - Matched required skills: Python, Java, HTML, CSS, SQL, Git and REST API
  - Missing required skills: None
- Status: PASS

Conclusion: The candidate recommendation and recruiter screening results were consistent for the tested job.

3.3 Resume Skill Extraction Accuracy Testing

Test SE-01 – Original Candidate Resume

- Resume: QA_Test_Candidate_Resume.pdf
- Expected Result: The system should accurately extract the skills explicitly listed in the resume.
- Actual Result: The system displayed the following skills:

Agile, CSS, FastAPI, Git, GitHub, HTML, Java, JavaScript, MySQL, Problem Solving, Python, REST API, Software Testing, SQL and SQLite.

However, several skills explicitly listed in the resume were not displayed, including:

- Manual Testing

- Functional Testing

- Regression Testing

- Test Case Design

- Bug Reporting

- Postman

- VS Code

- SDLC

- Status: FAIL

Conclusion: The system successfully extracted several relevant skills, but the extracted skill list was incomplete. This issue requires further investigation and correction.

3.4 Match Score and Label Accuracy Testing

Test SC-01 – Good-Match Resume

- Resume: QA_Test_Candidate_Resume.pdf
- Job: Junior Software Engineer
- Text similarity: 22.37%
- Weighted text score: 13.42 / 60
- Skill match: 100%
- Weighted skill score: 40 / 40
- Final match score: 53.42%
- Expected label: Good Match
- Actual label: Good Match
- Matched required skills: 7 out of 7
- Missing required skills: None
- Status: PASS

Test SC-02 – Low-Match Resume

- Resume: Sample_CV_Low_Skill_Match.pdf
- Job: Junior Software Engineer
- Text similarity: 2.97%
- Weighted text score: 1.78 / 60
- Skill match: 28.57%
- Weighted skill score: 11.43 / 40
- Final match score: 13.21%
- Expected label: Low Match
- Actual label: Low Match
- Matched required skills: HTML and CSS
- Missing required skills: Python, Java, SQL, Git and REST API
- Status: PASS

Score Calculation Verification

The application uses the following formula:

Final Score = (0.60 × Text Similarity) + (0.40 × Skill Match)

Both tested resume scores were consistent with the displayed formula and previous test results from 17 November 2026.

3.5 Regression Testing

The good-match and low-match resumes were screened again on 07 December 2026.

The latest results were consistent with the previous results from 17 November 2026.

- Good-match resume: 53.42% – Good Match.
- Low-match resume: 13.21% – Low Match.

Status: PASS

4. Overall Test Summary

Test Area| Result
Candidate privacy – Applicants page| PASS
Candidate privacy – Resume screening access| PASS
Candidate/recruiter skill consistency| PASS
Resume skill extraction accuracy| FAIL
Good-match score and label| PASS
Low-match score and label| PASS
Regression testing| PASS

Total test cases: 7

- Passed: 6
- Failed: 1

5. Identified Issue

Issue: Incomplete Resume Skill Extraction

The system does not display all skills explicitly listed in the tested resume. Important skills such as Postman, Manual Testing, Functional Testing, Regression Testing and Test Case Design were missing from the extracted skill list.

Recommendation: Review and improve the skill extraction process to identify and extract all relevant technical and testing skills accurately. Retest the affected resume after the correction.

6. Evidence Collected

The following evidence was captured from the application:

1. Recruiter Applicants page showing the candidate who applied.
2. Recruiter Resume Screening dropdown showing accessible resumes.
3. Candidate job recommendation and recruiter screening results for Junior Software Engineer.
4. Original candidate resume screening result showing 53.42% – Good Match.
5. Low-match resume screening result showing 13.21% – Low Match.
6. Extracted skill list showing the skills identified by the system.

7. Final Conclusion

The supervisor-feedback testing verified that the tested candidate privacy restrictions were working as expected. Candidate job recommendations and recruiter screening produced consistent results for the tested job. The good-match and low-match scores and labels were also accurate and consistent with the scoring formula.

However, the testing identified an issue with incomplete resume skill extraction. Several skills explicitly listed in the tested resume were not displayed by the system.

Therefore, the tested functionalities mostly passed, but the skill extraction issue requires correction and further testing before it can be considered fully resolved.