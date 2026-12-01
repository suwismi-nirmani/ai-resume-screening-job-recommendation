 
import re

SKILL_ALIASES = {
    # Programming languages
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js", "ecmascript"],
    "typescript": ["typescript"],
    "c++": ["c++", "cpp"],
    "c#": ["c#", "csharp"],
    "php": ["php"],
    "kotlin": ["kotlin"],

    # Web and frameworks
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "react": ["react", "reactjs", "react.js"],
    "angular": ["angular", "angularjs"],
    "vue": ["vue", "vue.js", "vuejs"],
    "node.js": ["node.js", "nodejs"],
    "express.js": ["express.js", "expressjs"],
    "django": ["django"],
    "flask": ["flask"],
    "fastapi": ["fastapi", "fast api"],
    "spring boot": ["spring boot", "springboot"],
    ".net": [".net", "dotnet", "asp.net"],
    "rest api": ["rest api", "rest apis", "restful", "restful api", "restful apis"],
    "tailwind css": ["tailwind", "tailwind css"],

    # Databases
    "sql": ["sql"],
    "mysql": ["mysql"],
    "postgresql": ["postgresql", "postgres"],
    "mongodb": ["mongodb", "mongo db"],
    "nosql": ["nosql", "no-sql"],
    "sqlite": ["sqlite"],

    # Cloud, DevOps and tools
    "git": ["git"],
    "github": ["github"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services"],
    "azure": ["azure", "microsoft azure"],
    "linux": ["linux", "ubuntu"],
    "ci/cd": ["ci/cd", "ci cd", "continuous integration"],

    # Data and AI
    "data analysis": ["data analysis", "data analytics", "analysing data", "analyzing data"],
    "excel": ["excel", "microsoft excel", "ms excel"],
    "power bi": ["power bi", "powerbi"],
    "tableau": ["tableau"],
    "statistics": ["statistics", "statistical analysis"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "machine learning": ["machine learning", "ml models"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch"],
    "data visualization": ["data visualization", "data visualisation"],

    # Testing and support
    "software testing": [
        "software testing", "manual testing", "unit testing", "test cases",
        "regression testing", "qa testing",
    ],
    "selenium": ["selenium"],
    "pytest": ["pytest"],
    "networking": ["networking", "computer networks", "tcp/ip"],
    "troubleshooting": ["troubleshooting", "troubleshoot"],
    "windows": ["windows"],

    # Design
    "figma": ["figma"],
    "ui/ux": ["ui/ux", "ui ux", "user experience", "ux design"],

    # Professional skills
    "communication": ["communication"],
    "problem solving": ["problem solving", "problem-solving"],
    "teamwork": ["teamwork", "team work", "team player"],
    "leadership": ["leadership"],
    "agile": ["agile", "scrum"],
}

# Having the left skill also means having the right skills.
SKILL_IMPLIES = {
    "mysql": ["sql"],
    "postgresql": ["sql"],
    "sqlite": ["sql"],
    "django": ["python"],
    "flask": ["python"],
    "fastapi": ["python"],
    "pandas": ["python"],
    "typescript": ["javascript"],
    "react": ["javascript"],
    "node.js": ["javascript"],
    "github": ["git"],
}


def preprocess_text(text: str) -> str:
    text = text.lower()

    # Preserve characters used in C++, C#, .NET, Node.js, CI/CD and UI/UX.
    text = re.sub(r"[^a-z0-9+#./\-\s]", " ", text)

    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------
# Skill extraction
#
# A skill is counted only when the resume CLAIMS it. Three kinds of text
# mention a skill word without claiming the skill, and are ignored:
#   1. Contact details: "nimal.python@gmail.com", "github.com/nimal"
#   2. Another meaning of the word: "I excel at teamwork", "react quickly",
#      "networking events", "time windows",
#      "sample resume created for software testing only"
#   3. Negation: "no experience with Java", "not familiar with Docker"
# ---------------------------------------------------------------------------

EMAIL_PATTERN = re.compile(r"\S+@\S+")
URL_PATTERN = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|\b[\w.-]+\.(?:com|org|io|dev|lk|me|app|co|edu)(?:/\S*)?",
    re.IGNORECASE,
)

# Sentence breaks: ". " "! " "? " "; " or a new line ("node.js" is not split).
SENTENCE_BREAK = re.compile(r"(?<=[.!?;])\s+|\n+")

# skill -> (words just BEFORE the match, words just AFTER the match) that
# show the word is not being used as a skill.
OTHER_MEANINGS = {
    "excel": (
        None,
        r"^\s*(?:at|in|on|under|as|beyond|academically|throughout)\b",
    ),
    "react": (
        r"\b(?:to|can|will|must|should|quickly|quick to)\s*$",
        r"^\s*(?:to|quickly|promptly|calmly|positively|fast|well)\b",
    ),
    "networking": (
        r"\b(?:professional|social|business|career)\s*$",
        r"^\s*(?:events?|sessions?|opportunit\w*|nights?|meetups?)\b",
    ),
    "windows": (
        r"\b(?:time|delivery|maintenance|launch|tight|short)\s*$",
        r"^\s*of\b",
    ),
    "software testing": (
        None,
        r"^\s*(?:only|purposes?)\b",
    ),
}

NEGATION_CUE = re.compile(
    r"\b(?:no|without(?: any)?)\s+(?:prior\s+|previous\s+)?"
    r"(?:experience|knowledge|exposure)\s+(?:with|in|of|on)\b"
    r"|\bnot\s+(?:yet\s+)?(?:familiar|experienced|proficient|skilled)\s+(?:with|in)\b"
    r"|\bunfamiliar\s+with\b"
    r"|\bnever\s+(?:used|worked\s+with)\b"
)
NEGATION_STOP = re.compile(r"\b(?:but|however|although|though|while|whereas|yet)\b")
NEGATION_MAX_WORDS = 6


def _remove_contact_details(text: str) -> str:
    return URL_PATTERN.sub(" ", EMAIL_PATTERN.sub(" ", text))


def _alias_pattern(alias: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9+#])" + re.escape(alias) + r"(?![a-z0-9+#])")


def _contains(cleaned_text: str, alias: str) -> bool:
    return _alias_pattern(alias).search(cleaned_text) is not None


def _is_negated(before: str) -> bool:
    """True when the words before a skill say the person does NOT have it."""
    cues = list(NEGATION_CUE.finditer(before))
    if not cues:
        return False
    gap = before[cues[-1].end():]
    if NEGATION_STOP.search(gap):
        return False
    # "no experience with Java, C# or Docker": the cue covers a short list.
    return len(re.findall(r"[a-z0-9+#.\-]+", gap)) <= NEGATION_MAX_WORDS


def _is_claimed(skill: str, sentence: str, start: int, end: int) -> bool:
    before, after = sentence[:start], sentence[end:]

    before_rule, after_rule = OTHER_MEANINGS.get(skill, (None, None))
    if before_rule and re.search(before_rule, before):
        return False
    if after_rule and re.search(after_rule, after):
        return False

    return not _is_negated(before)


def extract_skills(text: str) -> list[str]:
    detected = set()

    for raw_sentence in SENTENCE_BREAK.split(_remove_contact_details(text)):
        sentence = preprocess_text(raw_sentence)
        if not sentence:
            continue

        for skill, aliases in SKILL_ALIASES.items():
            if skill in detected:
                continue
            for alias in aliases:
                if any(
                    _is_claimed(skill, sentence, match.start(), match.end())
                    for match in _alias_pattern(alias).finditer(sentence)
                ):
                    detected.add(skill)
                    break

    for skill in list(detected):
        detected.update(SKILL_IMPLIES.get(skill, []))

    return sorted(detected)


def normalize_skill(skill: str) -> str:
    """Map a typed skill (for example "ReactJS") to its canonical form."""
    cleaned = preprocess_text(skill)

    for canonical, aliases in SKILL_ALIASES.items():
        if cleaned == canonical or cleaned in aliases:
            return canonical

    return cleaned


def normalize_skills(skills) -> list[str]:
    """Normalize, remove blanks and duplicates, and sort a list of skills."""
    return sorted({normalize_skill(skill) for skill in skills if skill and skill.strip()})

