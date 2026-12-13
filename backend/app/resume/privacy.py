"""Remove direct contact details before text leaves the server."""

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\w.])\+?\d[\d ()-]{8,}\d(?![\w.])")


def _phone(match: re.Match) -> str:
    # Date ranges such as "2019 - 2023" have eight digits; phone numbers have more.
    return "[PHONE]" if sum(c.isdigit() for c in match.group()) >= 10 else match.group()


def redact_contacts(text: str) -> str:
    return _PHONE.sub(_phone, _EMAIL.sub("[EMAIL]", text))
