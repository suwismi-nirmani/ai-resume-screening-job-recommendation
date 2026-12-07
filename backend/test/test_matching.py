import pytest

from app.matching import (
    compute_final_score,
    compute_skill_match,
    compute_text_similarities,
    rank_jobs,
)

JOBS = [
    {
        "id": 1,
        "title": "Python Developer",
        "description": "Build backend APIs using Python, FastAPI and SQL. Use Git.",
        "required_skills": ["python", "fastapi", "sql", "git"],
    },
    {
        "id": 2,
        "title": "Frontend Developer",
        "description": "Build web interfaces using React, JavaScript, HTML and CSS.",
        "required_skills": ["react", "javascript", "html", "css", "git"],
    },
]

PYTHON_RESUME = (
    "Backend developer with 2 years building REST APIs in Python and FastAPI. "
    "Designed SQL databases and used Git for version control."
)


# ---------- Skill match ----------

def test_skill_match_all_skills():
    result = compute_skill_match(["python", "sql"], ["python", "sql"])
    assert result["skill_match"] == 100.0
    assert result["missing_skills"] == []


def test_skill_match_partial():
    result = compute_skill_match(["python", "git"], ["python", "fastapi", "sql", "git"])
    assert result["skill_match"] == 50.0
    assert result["matched_skills"] == ["python", "git"]
    assert result["missing_skills"] == ["fastapi", "sql"]


def test_skill_match_ignores_case_and_duplicates():
    result = compute_skill_match(["Python"], ["python", "PYTHON", "sql"])
    assert result["skill_match"] == 50.0


def test_skill_match_no_required_skills():
    assert compute_skill_match(["python"], [])["skill_match"] == 0.0


# ---------- Final score ----------

def test_final_score_formula():
    # 0.60 x 50 + 0.40 x 75 = 30 + 30 = 60
    assert compute_final_score(50, 75) == 60.0


@pytest.mark.parametrize("text, skill, expected", [
    (0, 0, 0.0),
    (100, 100, 100.0),
    (100, 0, 60.0),
    (0, 100, 40.0),
])
def test_final_score_limits(text, skill, expected):
    assert compute_final_score(text, skill) == expected


# ---------- TF-IDF cosine similarity ----------

def test_identical_text_similarity_is_one():
    text = "python fastapi sql developer"
    assert compute_text_similarities(text, [text])[0] == pytest.approx(1.0)


def test_unrelated_text_similarity_is_zero():
    assert compute_text_similarities("python developer", ["nurse hospital"])[0] == 0.0


def test_similarity_values_between_zero_and_one():
    values = compute_text_similarities(PYTHON_RESUME, [job["description"] for job in JOBS])
    assert all(0.0 <= value <= 1.0 for value in values)


def test_empty_inputs():
    assert compute_text_similarities("python", []) == []
    assert compute_text_similarities("", ["the and of"]) == [0.0]


# ---------- Ranking ----------

def test_rank_jobs_orders_by_final_score():
    results = rank_jobs(PYTHON_RESUME, ["python", "fastapi", "sql", "git"], JOBS)

    assert [r["title"] for r in results] == ["Python Developer", "Frontend Developer"]
    assert [r["rank"] for r in results] == [1, 2]
    assert results[0]["final_score"] > results[1]["final_score"]


def test_rank_jobs_explanation_fields():
    result = rank_jobs(PYTHON_RESUME, ["python", "git"], JOBS)[0]

    for key in ["text_similarity", "skill_match", "final_score",
                "matched_skills", "missing_skills", "contribution", "reasons"]:
        assert key in result

    total = result["contribution"]["text_similarity"] + result["contribution"]["skill_match"]
    assert total == pytest.approx(result["final_score"], abs=0.02)


def test_rank_jobs_with_no_jobs():
    assert rank_jobs(PYTHON_RESUME, ["python"], []) == []


# ---------- Labels and single-job scoring ----------

@pytest.mark.parametrize("final, label", [
    (100, "Strong Match"),
    (55, "Strong Match"),
    (54.99, "Good Match"),
    (40, "Good Match"),
    (39.99, "Partial Match"),
    (20, "Partial Match"),
    (19.99, "Low Match"),
    (0, "Low Match"),
])
def test_label_follows_final_score(final, label):
    from app.matching import match_level
    assert match_level(final)[1] == label
    # The score parts no longer change the label.
    assert match_level(final, 0, 100)[1] == label
    assert match_level(final, 100, 0)[1] == label


def test_labels_follow_ranking_order():
    """A higher-ranked job never gets a lower label than a job below it."""
    from app.matching import MATCH_LEVELS
    order = {label: len(MATCH_LEVELS) - i for i, (_, label, _) in enumerate(MATCH_LEVELS)}
    order["Low Match"] = 0
    results = rank_jobs(PYTHON_RESUME, ["python", "sql"], JOBS)
    ranks = [order[r["match_label"]] for r in results]
    assert ranks == sorted(ranks, reverse=True)


def test_breakdown_adds_up_exactly():
    from app.matching import compute_final_score, score_contributions
    for text, skill in [(22.37, 100), (33.335, 66.67), (12.345, 14.29), (0.01, 0)]:
        parts = score_contributions(text, skill)
        assert round(parts["text_similarity"] + parts["skill_match"], 2) == compute_final_score(text, skill)


def test_custom_required_skill_found_in_resume_text():
    """A recruiter's skill that is not in the dictionary is matched in the text."""
    text = "Built responsive pages with Bootstrap and Python."
    result = compute_skill_match(["python"], ["Python", "Bootstrap"], text)
    assert result["matched_skills"] == ["python", "bootstrap"]
    assert result["skill_match"] == 100.0


def test_custom_required_skill_not_matched_when_negated():
    text = "Python developer. No experience with Bootstrap."
    result = compute_skill_match(["python"], ["Python", "Bootstrap"], text)
    assert result["missing_skills"] == ["bootstrap"]


def test_ranking_ties_are_deterministic():
    jobs = [
        {"id": 7, "title": "B Job", "description": "python", "required_skills": ["python"]},
        {"id": 3, "title": "A Job", "description": "python", "required_skills": ["python"]},
    ]
    first = [r["job_id"] for r in rank_jobs("python", ["python"], jobs)]
    second = [r["job_id"] for r in rank_jobs("python", ["python"], list(reversed(jobs)))]
    assert first == second == [3, 7]


def test_score_job_matches_rank_jobs():
    from app.matching import score_job
    ranked = {r["job_id"]: r for r in rank_jobs(PYTHON_RESUME, ["python"], JOBS)}
    single = score_job(PYTHON_RESUME, ["python"], JOBS[1], JOBS)
    assert single["final_score"] == ranked[2]["final_score"]
