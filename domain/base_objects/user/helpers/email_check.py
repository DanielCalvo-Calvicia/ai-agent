def is_plausible_email(text: str) -> bool:
    """Whether `text` has the shape of an email address: one "@", something before it and something after it, no blanks.

    It does not check that the domain exists or that the address is deliverable: the domain only keeps what is obviously wrong
    out, so a client's slip is refused when the session starts and not when the address is first used.
    """
    if any(character.isspace() for character in text):
        return False
    local, separator, domain = text.partition("@")
    return bool(separator) and bool(local) and bool(domain) and "@" not in domain
