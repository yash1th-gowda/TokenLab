"""Secure and non-secure random generation demonstrations."""

import random
import secrets
import string


DEFAULT_ALPHABET = string.ascii_uppercase + string.digits


def _validate_generation_inputs(length: int, alphabet: str) -> None:
    if length < 1:
        raise ValueError("length must be positive")
    if len(alphabet) < 2 or len(set(alphabet)) != len(alphabet):
        raise ValueError("alphabet must contain at least two unique characters")


def generate_secure_token(
    length: int = 14,
    alphabet: str = DEFAULT_ALPHABET,
) -> str:
    """Generate an offline CSPRNG demonstration, not a production policy.

    For a uniformly selected token, the maximum entropy is
    ``length * log2(len(alphabet))`` bits. The 14-character default over the
    36-character alphabet has about 72.4 bits of space; this example does not
    prescribe a production token length or account for system-level controls.
    """
    _validate_generation_inputs(length, alphabet)
    return "".join(secrets.choice(alphabet) for _ in range(length))


def generate_insecure_demo_token(
    length: int = 14,
    alphabet: str = DEFAULT_ALPHABET,
    seed: int | None = None,
) -> str:
    """Generate a Mersenne Twister example, never for secrets.

    This deterministic, non-cryptographic generator is included only to
    contrast with :func:`generate_secure_token`.
    """
    _validate_generation_inputs(length, alphabet)
    generator = random.Random(seed)
    return "".join(generator.choice(alphabet) for _ in range(length))
