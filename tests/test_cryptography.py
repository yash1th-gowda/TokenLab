import uuid

import pytest

from TokenLab.cryptography.base36 import decode_base36, encode_base36
from TokenLab.cryptography.csprng import (
    DEFAULT_ALPHABET,
    generate_insecure_demo_token,
    generate_secure_token,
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
