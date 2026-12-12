# Bug Fix Report – Round 3 (QA retest of the round 2 corrections)

**Project:** CareerMatch AI – AI Resume Screening and Job Recommendation System (Group 06)
**Branch:** `feature/backend` and `feature/frontend` → `develop`

## 1. Bugs reported

1. False-positive technical skill extraction from negative resume statements.
2. Recommendation score not changing after a profile skill update and page refresh.
3. Support message length validation inconsistency.

## 2. Bug 1 – Skills detected from negative statements

**Root cause.** Negations were recognised only from five fixed phrases ("no experience with", "not familiar with", "never used", …). The text cleaner also turned "don't" into "don t" and removed ":" and "(", so other wordings were missed:

| Resume text | Detected before | Detected now |
|---|---|---|
| I don't know Java. | Java | – |
| I haven't used MongoDB. | MongoDB | – |
| I lack experience in Kubernetes. | Kubernetes | – |
| Have no hands-on experience with AWS. | AWS | – |
| Never worked on React projects. | React, JavaScript | – |
| I cannot code in Java. / I can’t write Java code. | Java | – |
| Java: No experience | Java | – |
| Docker (not used) | Docker | – |
| No exposure to cloud platforms such as AWS or Azure. | AWS, Azure | – |

**Fix (`backend/app/nlp.py`).**
- Contractions are expanded before checking ("don't" → "do not", "can't" → "can not").
- Two general negation patterns replace the fixed phrases:
  - **A:** no / zero / without / lack (of) + optional adjective + experience, knowledge, exposure, …
  - **B:** not / never / unable to + up to 2 words + know, use, work, code, familiar, good, …
- A negation written **after** the skill is recognised ("Java: no experience", "Docker (not used)"), only when it ends the clause.
- A negation ends at "but", "however" or a new positive claim ("developed", "worked", "know"), so real skills in the same sentence are kept.

**Tests:** 21 negative sentences give no skill. 7 sentences that mix negations with real skills keep only the real skills, for example "No experience with Java; developed REST APIs in Python" → Python, REST API. Recommendation metrics did not change (F1@3 = 75.40%, Top-3 = 100%).

## 3. Bug 2 – Score not changing after a profile skill update

**Root cause.** Scores were recalculated correctly, but a typed skill only matched a job when it was written exactly like the dictionary entry. "Node JS", "React JS", "Java Script", "Python 3", "Git Hub", "Postgres SQL", "AWS Cloud", "Docker containers", "Communication Skills" and similar spellings were saved as new, unknown skills, so they never matched the job's required skill. The score therefore stayed the same, even after a page refresh.

**Fix (`normalize_skill` in `backend/app/nlp.py`).** A typed skill is matched:
1. exactly, or ignoring spaces, dots and hyphens ("Node JS" = "NodeJS" = "node.js");
2. without version numbers and describing words ("Python 3", "MySQL database", "AWS cloud");
3. by the single known skill it contains ("Selenium WebDriver" → Selenium).

Common short forms typed by users are accepted (TS, ML, C Sharp, Unit Test). This applies to profile skills, corrected resume skills and recruiters' required skills. Skills saved earlier are normalized again when scores are calculated, so no data has to be changed.

**Tests:** 19 spelling cases. New test: "Node JS" added on the profile raises the Node.js job's score, and the score is the same after a refresh. Browser check: Backend Developer (Node.js) went from 16.65% to 40.65%, and showed 40.65% again after refreshing the page.

## 4. Bug 3 – Support message length validation

**Root cause.** The form and the server counted differently:

| Rule | Form (before) | Server |
|---|---|---|
| Subject maximum | none | 150 |
| Spaces at start/end | counted | removed before counting |
| Error text | – | "String should have at least 3 characters" |

"   ab   " passed the form but was rejected by the server, and a 200-character subject could be typed but not sent.

**Fix.**
- **Shared limits:** the limits are defined once on each side and are the same: `SUPPORT_SUBJECT` / `SUPPORT_MESSAGE` in `schemas.py`, and `frontend/src/utils/limits.js`.
  - Subject: 3–150 characters.
  - Message: 10–2000 characters.
- **Counting:** both sides count after removing spaces at the start and end. Three or more blank lines in a row count as one.
- **Form:** shows a live counter ("2/150"), disables **Send** while a field is invalid, and sends the trimmed text.
- **Server:** returns a clear message, for example "Subject must be 3–150 characters (you entered 151)."

**Tests:** 11 boundary cases (3, 150, 151 characters, spaces only, spaces around short text). Browser check: the Send button is disabled for "   ab   " and for a 151-character subject, and enabled for valid text.

## 5. Results

- `python -m pytest` → **226 passed, 0 failed** (59 new tests).
- `python -m evaluation.evaluate` → unchanged: P@1 100%, F1@3 75.40%, R@5 95.14%, Top-3 100%.

## 6. Retest for QA

1. Upload a resume containing the sentences in the table in section 2. None of those skills should appear.
2. Add "Node JS" (or "React JS", "Python 3") on My Profile, then open and refresh Recommended Jobs. The matching jobs' scores should go up.
3. In Help & Support → Contact Support, try "   ab   ", a 151-character subject and a message of only spaces. Send should be disabled, and the counter should show the real length.
