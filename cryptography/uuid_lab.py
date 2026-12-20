"""UUID version demonstrations for offline experiments."""

import uuid


def generate_uuid1() -> uuid.UUID:
    """Generate UUIDv1; its timestamp and node may expose identifying metadata."""
    return uuid.uuid1()


def generate_uuid4() -> uuid.UUID:
    """Generate a random UUIDv4 for demonstration."""
    return uuid.uuid4()


def generate_uuid5(name: str, namespace: uuid.UUID = uuid.NAMESPACE_DNS) -> uuid.UUID:
    """Generate deterministic UUIDv5; it is unsuitable as a secret token.

    The same namespace and name always produce the same identifier, and UUIDv5
    is not a cryptographically random token generator.
    """
    if not name:
        raise ValueError("name must not be empty")
    return uuid.uuid5(namespace, name)
