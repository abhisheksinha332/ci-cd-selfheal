import re


PATTERNS = [
    (re.compile(r"(?i)(authorization:\s*bearer\s+)[^\s]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)((?:pat|token|password|secret|api[_-]?key)\s*[=:]\s*)[^\s]+"), r"\1[REDACTED]"),
    (re.compile(r"https://[^/\s]+:[^@\s]+@"), "https://[REDACTED]@"),
]


def sanitize_log(text: str) -> str:
    for pattern, replacement in PATTERNS:
        text = pattern.sub(replacement, text)
    return text[:50000]
