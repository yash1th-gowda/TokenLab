"""Base36 encoding and decoding for non-secret integer demonstrations."""

import string


_ALPHABET = string.digits + string.ascii_uppercase
_BASE = len(_ALPHABET)


def encode_base36(number: int) -> str:
    """Encode an integer as uppercase Base36, preserving its sign."""
    if not isinstance(number, int):
        raise TypeError("number must be an integer")
    if number == 0:
        return "0"

    negative = number < 0
    remainder_value = abs(number)
    digits: list[str] = []
    while remainder_value:
        remainder_value, remainder = divmod(remainder_value, _BASE)
        digits.append(_ALPHABET[remainder])
    encoded = "".join(reversed(digits))
    return f"-{encoded}" if negative else encoded


def decode_base36(value: str) -> int:
    """Decode a case-insensitive Base36 integer string."""
    if not value:
        raise ValueError("value must not be empty")

    negative = value.startswith("-")
    digits = value[1:] if negative else value
    if not digits:
        raise ValueError("value must contain Base36 digits")

    result = 0
    for character in digits.upper():
        try:
            digit = _ALPHABET.index(character)
        except ValueError as error:
            raise ValueError(f"invalid Base36 character: {character!r}") from error
        result = result * _BASE + digit
    return -result if negative else result
