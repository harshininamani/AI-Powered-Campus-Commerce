"""Strict email validation and canonical duplicate detection."""

import re

EMAIL_REGEX = re.compile(
    r"^[a-z0-9](?:[a-z0-9._-]{0,62}[a-z0-9])?@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,10}$"
)

BLOCKED_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "test.com",
    "fake.com",
    "dummy.com",
    "sample.com",
    "mailinator.com",
    "tempmail.com",
    "temp-mail.org",
    "yopmail.com",
    "guerrillamail.com",
    "10minutemail.com",
    "trashmail.com",
    # Common domain typos
    "gmail.con",
    "gmail.cm",
    "gamil.com",
    "gmial.com",
    "gmai.com",
    "yaho.com",
    "yahoo.con",
    "outlok.com",
    "hotmal.com",
}


def validate_and_canonicalize_email(raw_email: str) -> tuple[str, str]:
    """Validate strict email structure, reject fake/typo domains & '+' aliases, and return (normalized, canonical)."""
    email = (raw_email or "").strip().lower()
    if not email or "@" not in email:
        raise ValueError("Please enter a valid email address.")

    if "+" in email.split("@", 1)[0]:
        raise ValueError("Email aliases with '+' are not permitted. Use your primary email ID.")

    if ".." in email:
        raise ValueError("Email address cannot contain consecutive dots ('..').")

    if not EMAIL_REGEX.match(email):
        raise ValueError("Invalid email format. Enter a proper email like name@college.edu or name@gmail.com.")

    local, domain = email.split("@", 1)
    if domain in BLOCKED_DOMAINS:
        raise ValueError(f"Email domain '{domain}' is not accepted. Please use a real email ID.")

    if domain.endswith(".con"):
        raise ValueError(f"Did you mean '.com' instead of '.con' in '{domain}'?")

    # Canonicalize Gmail / Googlemail dot-insensitivity so a.b@gmail.com and ab@gmail.com are caught as duplicates
    canonical_local = local
    canonical_domain = "gmail.com" if domain == "googlemail.com" else domain
    if canonical_domain == "gmail.com":
        canonical_local = local.replace(".", "")

    canonical = f"{canonical_local}@{canonical_domain}"
    return email, canonical
