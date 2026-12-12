
import re

# skill dictionary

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

    # Testing and quality assurance
    "software testing": ["software testing", "qa testing", "quality assurance testing"],
    "manual testing": ["manual testing"],
    "functional testing": ["functional testing"],
    "regression testing": ["regression testing"],
    "unit testing": ["unit testing", "unit tests"],
    "api testing": ["api testing"],
    "test case design": [
        "test case design", "test cases", "test case writing", "writing test cases",
        "test case preparation",
    ],
    "bug reporting": ["bug reporting", "bug reports", "defect reporting", "bug tracking", "defect tracking"],
    "selenium": ["selenium"],
    "pytest": ["pytest"],
    "postman": ["postman"],
    "jira": ["jira"],
    "sdlc": ["sdlc", "software development life cycle", "software development lifecycle"],
    "vs code": ["vs code", "vscode", "visual studio code"],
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
    "manual testing": ["software testing"],
    "functional testing": ["software testing"],
    "regression testing": ["software testing"],
    "unit testing": ["software testing"],
    "api testing": ["software testing"],
    "test case design": ["software testing"],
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
    # "under the leadership of Dr. Perera" describes someone else.
    "leadership": (
        r"\bunder\s+(?:the\s+)?$",
        r"^\s*of\b",
    ),
    # "Communication address: ..." is a contact detail, not a skill.
    "communication": (
        None,
        r"^\s*(?:address|details|no\.?|number)\b",
    ),
    # "No-SQL" is NoSQL, not SQL.
    "sql": (r"\bno[\s\-]$", None),
    # "a postman delivered ..." (the job, not the API tool).
    "postman": (r"\b(?:a|the|as\s+a)\s+$", None),
}

# Negative statements. Contractions are expanded first ("don't" -> "do not",
# "can't" -> "can not"), so two general patterns cover most wordings:
#   A. no / zero / without / lack (of) + [adjective] + experience/knowledge/...
#      "no experience with", "lack experience in", "no hands-on exposure to"
#   B. not / never / unable to + (up to 2 words) + know/use/work/familiar/...
#      "do not know", "have not used", "never worked on", "not good at"
_NEG_NOUN = (
    r"(?:experience|knowledge|exposure|expertise|familiarity|proficiency|skills?|"
    r"background|understanding|training|idea)"
)
_NEG_ADJ = (
    r"(?:prior|previous|professional|practical|hands-on|hands\s+on|real|formal|commercial|"
    r"industry|industrial|any|much|enough|working|deep|solid|real-world|technical)"
)
_NEG_VERB = (
    r"(?:familiar|experienced|proficient|skilled|good|strong|comfortable|confident|competent|"
    r"knowledgeable|use|used|using|work|worked|working|know|known|knowing|learn|learned|learnt|"
    r"code|coding|write|writing|wrote|written|build|built|develop|developed|implement|implemented|"
    r"apply|applied|program|programmed|tried|trained|exposed|have|had|possess|handled|studied|touched)"
)
_NEG_PREP = r"(?:\s+(?:with|in|on|at|to|of|for|using|regarding|how\s+to\s+use|any|experience\s+(?:with|in|of|on)|knowledge\s+(?:of|in|on)))*"
NEGATION_CUE = re.compile(
    r"\b(?:no|zero|without(?:\s+any)?|lack(?:s|ing|ed)?(?:\s+of)?|little\s+or\s+no|not\s+much|minimal)\s+"
    rf"(?:{_NEG_ADJ}\s+){{0,2}}{_NEG_NOUN}\b{_NEG_PREP}"
    rf"|\b(?:not|never|unable\s+to)\s+(?:[a-z]+\s+){{0,2}}?{_NEG_VERB}\b{_NEG_PREP}"
    rf"|\bunfamiliar\s+with\b"
)
# A negation written AFTER the skill: "Java: no experience", "Docker (not used)",
# "Kubernetes - not yet learned". It must end the clause, so a skill list such
# as "Python, Java" is never affected.
NEGATION_AFTER = re.compile(
    r"^\s*(?:[:(\-]|\s-)\s*(?:no|none|not|never|zero)\b(?:\s+[a-z\-]+){0,3}\s*(?:[),;.]|$)"
)
# Wanting to learn a skill is not having it: "willing to learn Docker",
# "hoping to gain experience in AWS", "interested in learning React".
ASPIRATION_CUE = re.compile(
    r"\b(?:willing|eager|keen|hoping|hope|plan(?:ning)?|want(?:ing)?|wish(?:ing)?|"
    r"would\s+like|looking\s+forward)\s+to\s+(?:learn|study|explore|gain|acquire|develop|improve)\b"
    r"|\binterested\s+in\s+learning\b"
)

# Everything after a "References" / "Referees" heading describes other
# people ("Mr. A. Silva, Senior Python Developer"), not the candidate.
REFERENCES_HEADING = re.compile(
    r"^\s*(?:references?|referees?|non[\s\-]related\s+referees?)\s*:?\s*$",
    re.IGNORECASE | re.MULTILINE,
)

# These words end a negation: "no experience with Java, but I know Python",
# "no experience with Java; developed apps in Python".
NEGATION_STOP = re.compile(
    r"\b(?:but|however|although|though|while|whereas|yet|except|developed|built|created|"
    r"implemented|designed|worked|skilled|proficient|experienced|expert|know|knows)\b"
)
NEGATION_MAX_WORDS = 6


def _clean_sentence(raw: str) -> str:
    """
    Like preprocess_text, but for skill extraction: contractions are expanded
    ("don't" -> "do not") and the punctuation that shows sentence structure
    (, : ( )) is kept, so negations before or after a skill can be read.
    """
    text = raw.lower().replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-")
    text = re.sub(r"\bcan'?t\b|\bcannot\b", "can not", text)
    text = re.sub(r"\bwon'?t\b", "will not", text)
    text = re.sub(r"n't\b", " not", text)
    text = re.sub(r"\b(do|does|did|have|has|had|is|are|was|were|should|could|would)nt\b", r"\1 not", text)
    text = re.sub(r"[^a-z0-9+#./\-\s,:()]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _remove_references(text: str) -> str:
    match = REFERENCES_HEADING.search(text)
    return text[: match.start()] if match else text


def _remove_contact_details(text: str) -> str:
    return URL_PATTERN.sub(" ", EMAIL_PATTERN.sub(" ", text))


def _alias_pattern(alias: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9+#])" + re.escape(alias) + r"(?![a-z0-9+#])")


def _contains(cleaned_text: str, alias: str) -> bool:
    return _alias_pattern(alias).search(cleaned_text) is not None


def _is_negated(before: str) -> bool:
    """True when the words before a skill say the person does NOT have it
    ("no experience with ...") or only wants to learn it ("willing to learn ...")."""
    cues = list(NEGATION_CUE.finditer(before)) + list(ASPIRATION_CUE.finditer(before))
    cues.sort(key=lambda cue: cue.end())
    if not cues:
        return False
    gap = before[cues[-1].end():]
    if NEGATION_STOP.search(gap):
        return False
    # "no experience with Java, C# or Docker": the cue covers a short list.
    return len(re.findall(r"[a-z0-9+#.\-]+", gap)) <= NEGATION_MAX_WORDS


def _is_claimed(skill: str | None, sentence: str, start: int, end: int) -> bool:
    before, after = sentence[:start], sentence[end:]

    before_rule, after_rule = OTHER_MEANINGS.get(skill, (None, None))
    if before_rule and re.search(before_rule, before):
        return False
    if after_rule and re.search(after_rule, after):
        return False

    return not _is_negated(before) and not NEGATION_AFTER.search(after)


def extract_skills(text: str, include_implied: bool = True) -> list[str]:
    detected = set()

    text = _remove_contact_details(_remove_references(text))
    for raw_sentence in SENTENCE_BREAK.split(text):
        sentence = _clean_sentence(raw_sentence)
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

    if include_implied:
        for skill in list(detected):
            detected.update(SKILL_IMPLIES.get(skill, []))

    return sorted(detected)


def resume_claims(text: str, phrase: str) -> bool:
    """
    True when the resume claims a skill that is not in SKILL_ALIASES, for
    example a recruiter's custom required skill such as "Bootstrap". The same
    rules as extract_skills apply (contact details, references, negation).
    """
    phrase = preprocess_text(phrase)
    if not phrase:
        return False
    pattern = _alias_pattern(phrase)
    text = _remove_contact_details(_remove_references(text))
    for raw_sentence in SENTENCE_BREAK.split(text):
        sentence = _clean_sentence(raw_sentence)
        for match in pattern.finditer(sentence):
            if _is_claimed(None, sentence, match.start(), match.end()):
                return True
    return False


# Short forms accepted when a person TYPES a skill (profile, skill review,
# job form). They are not used to search resume text, where they are too
# ambiguous ("ts", "ml").
TYPED_ALIASES = {
    "ts": "typescript", "ml": "machine learning", "dl": "deep learning",
    "c sharp": "c#", "csharp": "c#", "cpp": "c++", "postgre": "postgresql",
    "postgres sql": "postgresql", "unit test": "unit testing", "unit tests": "unit testing",
    "ux/ui": "ui/ux", "ui design": "ui/ux", "ux design": "ui/ux", "test cases": "test case design",
    "rest": "rest api", "restful": "rest api", "sklearn": "scikit-learn", "k8s": "kubernetes",
}
# Words that only describe a skill: "Python 3", "MySQL database", "AWS cloud",
# "Docker containers", "communication skills", "Linux OS", "Windows 10".
_SKILL_SUFFIX = re.compile(
    r"(?:\s+(?:v?\d+(?:\.\d+)*|skills?|language|programming|framework|library|libraries|"
    r"database|databases|db|cloud|containers?|os|tools?|platform|basics|fundamentals))+$"
)


def _compact(text: str) -> str:
    return re.sub(r"[\s.\-_/]", "", text)


_EXACT = {}
_COMPACT = {}
for _canonical, _aliases in SKILL_ALIASES.items():
    for _name in [_canonical, *_aliases]:
        _EXACT.setdefault(_name, _canonical)
        _COMPACT.setdefault(_compact(_name), _canonical)
for _name, _canonical in TYPED_ALIASES.items():
    _EXACT.setdefault(_name, _canonical)
    _COMPACT.setdefault(_compact(_name), _canonical)


def _lookup(cleaned: str) -> str | None:
    return _EXACT.get(cleaned) or _COMPACT.get(_compact(cleaned))


def normalize_skill(skill: str) -> str:
    """
    Map a typed skill to its canonical form, however it was written:
    "ReactJS", "React JS", "React.js" -> "react"; "Node JS" -> "node.js";
    "Java Script" -> "javascript"; "Python 3" -> "python";
    "MySQL database" -> "mysql"; "Selenium WebDriver" -> "selenium".
    A skill that is not in the dictionary is returned cleaned, so it can
    still be matched with a job's skill typed the same way.
    """
    cleaned = preprocess_text(skill)
    if not cleaned:
        return cleaned

    # 1. Exact name or alias, ignoring spaces, dots and hyphens ("node js").
    found = _lookup(cleaned)
    if found:
        return found

    # 2. Without version numbers and describing words ("python 3", "aws cloud").
    shorter = _SKILL_SUFFIX.sub("", cleaned).strip()
    shorter = re.sub(r"(?<=[a-z])\d+$", "", shorter)  # "python3" -> "python"
    if shorter and shorter != cleaned:
        found = _lookup(shorter)
        if found:
            return found

    # 3. The phrase contains exactly one known skill ("selenium webdriver").
    found = extract_skills(skill, include_implied=False)
    if len(found) == 1:
        return found[0]

    return cleaned


def normalize_skills(skills) -> list[str]:
    """Normalize, remove blanks and duplicates, and sort a list of skills."""
    return sorted({normalize_skill(skill) for skill in skills if skill and skill.strip()})


def expand_skills(skills) -> list[str]:
    """
    Normalize a skill list and add the skills it implies ("MySQL" -> SQL,
    "Manual Testing" -> Software Testing). Extracted skills already include
    these, so applying the same rule to profile and corrected skills keeps
    every skill source consistent.
    """
    expanded = set(normalize_skills(skills))
    for skill in list(expanded):
        expanded.update(SKILL_IMPLIES.get(skill, []))
    return sorted(expanded)
