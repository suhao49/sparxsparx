"""Deterministic random streams.

Every random draw comes from a stream derived from (seed, *keys), e.g.
(seed, t, "harvest") or (seed, t, "theft", actor_id). A retried or failed
model call therefore cannot shift any other draw.
"""
import hashlib
import random


def stream(seed: int, *keys) -> random.Random:
    digest = hashlib.sha256(repr((seed,) + tuple(keys)).encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))
