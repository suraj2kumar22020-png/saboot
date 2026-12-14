"""Ed25519 signed receipts — pure Python, stdlib only (RFC 8032).

Why hand-rolled: Saboot's core promise is zero dependencies and fully
offline. Signing covers a 64-hex-char receipt hash, so pure-Python speed
is irrelevant here. Correctness is pinned by the RFC 8032 test vectors in
tests/test_loop3.py. Keys never leave the machine; a signature proves
"this receipt was produced by whoever holds this key", nothing more.
"""
from __future__ import annotations

import hashlib
import os

_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q) % _Q
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * pow(5, _Q - 2, _Q)) % _Q
_BX = _xrecover(_BY)
_B = [_BX % _Q, _BY % _Q]


def _edwards(P: list, Q: list) -> list:
    x1, y1 = P
    x2, y2 = Q
    denom = pow(1 + _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    x3 = (x1 * y2 + x2 * y1) * denom % _Q
    denom2 = pow(1 - _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    y3 = (y1 * y2 + x1 * x2) * denom2 % _Q
    return [x3, y3]


def _scalarmult(P: list, e: int) -> list:
    if e == 0:
        return [0, 1]
    Q = _scalarmult(P, e // 2)
    Q = _edwards(Q, Q)
    if e & 1:
        Q = _edwards(Q, P)
    return Q


def _encodeint(y: int) -> bytes:
    return y.to_bytes(32, "little")


def _encodepoint(P: list) -> bytes:
    bits = [(P[1] >> i) & 1 for i in range(255)] + [P[0] & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8)) for i in range(32))


def _decodeint(s: bytes) -> int:
    return int.from_bytes(s, "little")


def _decodepoint(s: bytes) -> list:
    y = _decodeint(s) & ((1 << 255) - 1)
    sign = (s[31] >> 7) & 1
    x = _xrecover(y)
    if x & 1 != sign:
        x = _Q - x
    return [x, y]


def _hint(m: bytes) -> int:
    return int.from_bytes(hashlib.sha512(m).digest(), "little")


def _secret_expand(seed: bytes) -> tuple[int, bytes]:
    h = hashlib.sha512(seed).digest()
    a = 2**254 + sum(2**i * ((h[i // 8] >> (i % 8)) & 1) for i in range(3, 254))
    return a, h[32:]


def public_key(seed: bytes) -> bytes:
    """32-byte Ed25519 public key from a 32-byte seed."""
    a, _ = _secret_expand(seed)
    return _encodepoint(_scalarmult(_B, a))


def sign(seed: bytes, message: bytes) -> bytes:
    """64-byte Ed25519 signature of message under the seed's key."""
    a, prefix = _secret_expand(seed)
    pk = _encodepoint(_scalarmult(_B, a))
    r = _hint(prefix + message)
    R = _scalarmult(_B, r)
    S = (r + _hint(_encodepoint(R) + pk + message) * a) % _L
    return _encodepoint(R) + _encodeint(S)


def verify(pk: bytes, message: bytes, signature: bytes) -> bool:
    """True iff signature is valid for message under public key pk."""
    if len(pk) != 32 or len(signature) != 64:
        return False
    try:
        R = _decodepoint(signature[:32])
        A = _decodepoint(pk)
    except Exception:
        return False
    S = _decodeint(signature[32:])
    if S >= _L:
        return False
    h = _hint(signature[:32] + pk + message)
    return _scalarmult(_B, S) == _edwards(R, _scalarmult(A, h))


def generate_seed() -> bytes:
    return os.urandom(32)
