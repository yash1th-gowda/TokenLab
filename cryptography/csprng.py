"""Secure and non-secure random generation demonstrations."""

import random
import secrets
import string


DEFAULT_ALPHABET = string.ascii_uppercase + string.digits
SYNTHETIC_TOKEN_PREFIX = "TL-SYNTH-"
MAX_SYNTHETIC_BATCH_SIZE = 10_000


def _validate_generation_inputs(length: object, alphabet: object) -> None:
    if isinstance(length, bool) or not isinstance(length, int):
        raise ValueError("length must be a positive integer")
    if length < 1:
        raise ValueError("length must be a positive integer")
    if not isinstance(alphabet, str):
        raise ValueError("alphabet must be a string")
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


def generate_synthetic_token_batch(
    count: int = 5,
    length: int = 14,
    alphabet: str = DEFAULT_ALPHABET,
) -> tuple[str, ...]:
    """Generate unique, visibly marked fictional tokens using the system CSPRNG.

    The maximum batch size is :data:`MAX_SYNTHETIC_BATCH_SIZE` to bound memory
    use and collision-retry work in this educational toolkit.
    ``length`` applies to the random payload; every returned value also has the
    fixed ``TL-SYNTH-`` prefix so it cannot be confused with an unmarked sample.
    The prefix is not part of the selectable alphabet or payload length.
    """
    if isinstance(count, bool) or not isinstance(count, int):
        raise ValueError("count must be a positive integer")
    if count < 1:
        raise ValueError("count must be a positive integer")
    if count > MAX_SYNTHETIC_BATCH_SIZE:
        raise ValueError(
            f"count must not exceed {MAX_SYNTHETIC_BATCH_SIZE}"
        )
    _validate_generation_inputs(length, alphabet)

    capacity = 1
    for _ in range(length):
        capacity *= len(alphabet)
        if capacity >= count:
            break
    if capacity < count:
        raise ValueError(
            "count exceeds the number of unique tokens available for this "
            "length and alphabet"
        )

    tokens: list[str] = []
    seen: set[str] = set()
    while len(tokens) < count:
        payload = "".join(secrets.choice(alphabet) for _ in range(length))
        token = f"{SYNTHETIC_TOKEN_PREFIX}{payload}"
        if token not in seen:
            seen.add(token)
            tokens.append(token)
    return tuple(tokens)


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
