import uuid

import pytest

from TokenLab.cryptography.base36 import decode_base36, encode_base36
from TokenLab.cryptography.csprng import (
    DEFAULT_ALPHABET,
    MAX_SYNTHETIC_BATCH_SIZE,
    SYNTHETIC_TOKEN_PREFIX,
    generate_insecure_demo_token,
    generate_secure_token,
    generate_synthetic_token_batch,
)
from TokenLab.cryptography.hmac_lab import (
    generate_hmac_sha256,
    verify_hmac_sha256,
)
from TokenLab.cryptography.uuid_lab import (
    generate_uuid1,
    generate_uuid4,
    generate_uuid5,
)


@pytest.mark.parametrize("number", [0, 1, 35, 36, 12345, -1, -987654321])
def test_base36_round_trip(number: int) -> None:
    encoded = encode_base36(number)

    assert decode_base36(encoded) == number


def test_base36_decoding_is_case_insensitive_and_rejects_bad_values() -> None:
    assert decode_base36("z") == 35
    for value in ("", "-", "A!", "+1"):
        with pytest.raises(ValueError):
            decode_base36(value)


def test_random_generators_validate_length_and_alphabet() -> None:
    token = generate_secure_token(32)
    assert len(token) == 32
    assert set(token) <= set(DEFAULT_ALPHABET)
    assert generate_insecure_demo_token(20, seed=4) == (
        generate_insecure_demo_token(20, seed=4)
    )
    with pytest.raises(ValueError):
        generate_secure_token(0)


@pytest.mark.parametrize("generator", [generate_secure_token, generate_insecure_demo_token])
@pytest.mark.parametrize("length", [0, -1, 1.5, True, "4"])
def test_single_token_generators_reject_invalid_lengths(generator, length) -> None:
    with pytest.raises(ValueError, match="length must be a positive integer"):
        generator(length)


@pytest.mark.parametrize("generator", [generate_secure_token, generate_insecure_demo_token])
@pytest.mark.parametrize("alphabet", [None, 12, "", "A", "AAB"])
def test_single_token_generators_reject_invalid_alphabets(generator, alphabet) -> None:
    with pytest.raises(ValueError):
        generator(alphabet=alphabet)


def test_synthetic_batch_generates_five_unique_marked_tokens(monkeypatch) -> None:
    monkeypatch.setattr(
        "TokenLab.cryptography.csprng.random.Random",
        lambda *_args, **_kwargs: pytest.fail(
            "secure batch generation must not use random.Random"
        ),
    )
    tokens = generate_synthetic_token_batch(count=5, length=14)

    assert len(tokens) == 5
    assert len(set(tokens)) == 5
    assert all(token.startswith(SYNTHETIC_TOKEN_PREFIX) for token in tokens)
    assert all(len(token.removeprefix(SYNTHETIC_TOKEN_PREFIX)) == 14 for token in tokens)
    assert all(
        set(token.removeprefix(SYNTHETIC_TOKEN_PREFIX)) <= set(DEFAULT_ALPHABET)
        for token in tokens
    )


def test_synthetic_batch_retries_collisions_and_keeps_generation_order(
    monkeypatch,
) -> None:
    choices = iter("AAAAABABBA")
    monkeypatch.setattr(
        "TokenLab.cryptography.csprng.secrets.choice",
        lambda _alphabet: next(choices),
    )

    tokens = generate_synthetic_token_batch(count=3, length=2, alphabet="AB")

    assert tokens == (
        f"{SYNTHETIC_TOKEN_PREFIX}AA",
        f"{SYNTHETIC_TOKEN_PREFIX}AB",
        f"{SYNTHETIC_TOKEN_PREFIX}BA",
    )


@pytest.mark.parametrize(
    ("count", "length", "alphabet"),
    [
        (0, 4, "AB"),
        (-1, 4, "AB"),
        (1.5, 4, "AB"),
        ("1", 4, "AB"),
        (None, 4, "AB"),
        (True, 4, "AB"),
        (1, 0, "AB"),
        (1, -1, "AB"),
        (1, 1.5, "AB"),
        (1, "4", "AB"),
        (1, True, "AB"),
        (1, 3, ""),
        (1, 3, "A"),
        (1, 3, "AAB"),
        (1, 3, None),
        (1, 3, 42),
        (3, 1, "AB"),
    ],
)
def test_synthetic_batch_rejects_invalid_or_impossible_inputs(
    count: object,
    length: object,
    alphabet: object,
) -> None:
    with pytest.raises(ValueError):
        generate_synthetic_token_batch(count, length, alphabet)


def test_synthetic_batch_accepts_documented_maximum() -> None:
    tokens = generate_synthetic_token_batch(
        MAX_SYNTHETIC_BATCH_SIZE,
        length=4,
        alphabet=DEFAULT_ALPHABET,
    )

    assert len(tokens) == MAX_SYNTHETIC_BATCH_SIZE
    assert len(set(tokens)) == MAX_SYNTHETIC_BATCH_SIZE


def test_synthetic_batch_rejects_above_maximum_before_generation(monkeypatch) -> None:
    monkeypatch.setattr(
        "TokenLab.cryptography.csprng.secrets.choice",
        lambda _alphabet: pytest.fail("generation started before size validation"),
    )

    with pytest.raises(ValueError, match="must not exceed"):
        generate_synthetic_token_batch(MAX_SYNTHETIC_BATCH_SIZE + 1)


def test_hmac_generation_and_verification() -> None:
    key, message = b"synthetic-test-key", b"offline message"
    signature = generate_hmac_sha256(key, message)

    assert verify_hmac_sha256(key, message, signature)
    assert not verify_hmac_sha256(key, b"changed", signature)
    assert not verify_hmac_sha256(key, message, "not-hex")
    with pytest.raises(ValueError):
        generate_hmac_sha256(b"", message)


def test_uuid_versions_and_deterministic_uuid5() -> None:
    namespace = uuid.NAMESPACE_DNS

    assert generate_uuid1().version == 1
    assert generate_uuid4().version == 4
    assert generate_uuid5("example.invalid", namespace).version == 5
    assert generate_uuid5("example.invalid", namespace) == generate_uuid5(
        "example.invalid", namespace
    )
    with pytest.raises(ValueError):
        generate_uuid5("")
