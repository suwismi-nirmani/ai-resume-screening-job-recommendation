from app.nlp import extract_skills, normalize_skill, preprocess_text


def test_preprocess_lowercases_and_keeps_tech_symbols():
    assert preprocess_text("C++, C# & Node.js!") == "c++ c# node.js"


def test_extracts_common_skills():
    skills = extract_skills("Built APIs in Python with FastAPI and React.js frontends.")
    assert {"python", "fastapi", "react"} <= set(skills)


def test_does_not_confuse_java_and_javascript():
    assert "java" not in extract_skills("Frontend work in JavaScript")
    assert "javascript" not in extract_skills("Backend work in Java")


def test_multi_word_and_soft_skills():
    skills = extract_skills("Strong problem-solving and communication. Machine learning projects.")
    assert {"problem solving", "communication", "machine learning"} <= set(skills)


def test_implied_skills():
    # PostgreSQL implies SQL, Django implies Python.
    skills = extract_skills("Worked with PostgreSQL and Django")
    assert {"postgresql", "sql", "django", "python"} <= set(skills)


def test_no_skills_in_unrelated_text():
    assert extract_skills("I enjoy cooking and gardening on weekends.") == []


def test_normalize_skill_aliases():
    assert normalize_skill("ReactJS") == "react"
    assert normalize_skill("  Postgres ") == "postgresql"
    assert normalize_skill("Public Speaking") == "public speaking"


# ---------- Madam's point 3: inaccurate skill extraction ----------

import pytest


@pytest.mark.parametrize("text, wrong_skill", [
    ("Sample resume created for software testing only.", "software testing"),   # Issue #41
    ("I excel at teamwork and excel in exams.", "excel"),
    ("Able to react quickly to customer issues.", "react"),
    ("Attended networking events and professional networking sessions.", "networking"),
    ("Email: nimal.python@gmail.com", "python"),
    ("Portfolio: github.com/nimal", "github"),
    ("No experience with Java.", "java"),
    ("Not familiar with Docker or Kubernetes.", "docker"),
    ("Not familiar with Docker or Kubernetes.", "kubernetes"),
    ("Planned work in short time windows.", "windows"),
])
def test_mentions_that_are_not_skill_claims_are_ignored(text, wrong_skill):
    assert wrong_skill not in extract_skills(text)


@pytest.mark.parametrize("text, skill", [
    ("Skills: Excel, Power BI", "excel"),
    ("Built single page apps with React and Redux.", "react"),
    ("Configured routers and computer networking (TCP/IP).", "networking"),
    ("Installed Windows 10 on office laptops.", "windows"),
    ("Wrote test cases and did regression testing.", "software testing"),
    ("No experience with Java, but strong in Python.", "python"),
    ("Version control with Git and GitHub.", "github"),
    ("Used MongoDB and other NoSQL databases.", "nosql"),
])
def test_real_skills_are_still_found(text, skill):
    assert skill in extract_skills(text)


def test_negation_only_covers_a_short_list():
    skills = extract_skills("No experience with Java or C#, however I built many projects using Python.")
    assert "java" not in skills and "c#" not in skills
    assert "python" in skills


# ---------- Second feedback round: testing skills and false positives ----------

QA_RESUME = (
    "Skills: Manual Testing, Functional Testing, Regression Testing, Test Case Design, "
    "Bug Reporting, Postman, VS Code, SDLC, Jira, API Testing"
)


@pytest.mark.parametrize("skill", [
    "manual testing", "functional testing", "regression testing", "test case design",
    "bug reporting", "postman", "vs code", "sdlc", "jira", "api testing",
])
def test_testing_skills_from_qa_report_are_detected(skill):
    assert skill in extract_skills(QA_RESUME)


def test_testing_skills_imply_software_testing():
    assert "software testing" in extract_skills("Manual testing of web applications.")


@pytest.mark.parametrize("text, skill", [
    ("References\nMr. K. Fernando, Senior Java Developer, ABC (Pvt) Ltd", "java"),
    ("Referees:\nDr. A. Silva, Head of Python Society", "python"),
    ("I am willing to learn Docker.", "docker"),
    ("Eager to learn AWS and cloud tools.", "aws"),
    ("Interested in learning React.", "react"),
    ("Worked under the leadership of Dr. Perera.", "leadership"),
    ("Communication address: 12 Galle Road, Colombo.", "communication"),
    ("Experience with No-SQL databases.", "sql"),
])
def test_second_round_false_positives(text, skill):
    assert skill not in extract_skills(text)


def test_skills_before_references_are_kept():
    text = "Skills: Python, Git\nReferences\nMr. B. Perera, Java Lead"
    skills = extract_skills(text)
    assert "python" in skills and "git" in skills and "java" not in skills


def test_real_leadership_and_communication_still_detected():
    skills = extract_skills("Strong communication and leadership skills.")
    assert "communication" in skills and "leadership" in skills

