"""Binary asyncpg codec for pgvector's `vector` type.

Without a codec, asyncpg receives pgvector values in text form
('[0.0123,-0.0456,...]'), about 3.6 KB per 384-dim embedding. The binary
wire format is 2 + 2 + 4*dim bytes (~1.5 KB), so registering this codec cuts
embedding egress from Supabase by ~57% with no change to the values: both
forms carry the same float32 numbers.

Binary layout (pgvector src/vector.c vector_send/vector_recv):
    int16 dim | int16 unused (0) | dim x float4, all big-endian.

Decoded values are list[float], which `recs.profile._parse_pgvector` already
accepts. The encoder accepts either a sequence of floats or the
'[v1,v2,...]' literal that `routers/search.py` binds, so existing call
sites keep working unchanged.
"""

from __future__ import annotations

import struct
from collections.abc import Sequence

_HEADER = struct.Struct(">HH")


def _decode(data: bytes) -> list[float]:
    dim, _unused = _HEADER.unpack_from(data, 0)
    return list(struct.unpack_from(f">{dim}f", data, _HEADER.size))


def _encode(value: str | Sequence[float]) -> bytes:
    if isinstance(value, str):
        s = value.strip()
        if s.startswith("[") and s.endswith("]"):
            s = s[1:-1]
        floats = [float(x) for x in s.split(",")] if s.strip() else []
    else:
        floats = [float(x) for x in value]
    return _HEADER.pack(len(floats), 0) + struct.pack(f">{len(floats)}f", *floats)


async def register_vector_codec(conn) -> None:
    """Register on a raw asyncpg connection. Safe to call when the extension
    is missing (e.g. a fresh local DB): it silently skips."""
    schema = await conn.fetchval(
        "select n.nspname from pg_type t join pg_namespace n on n.oid = t.typnamespace "
        "where t.typname = 'vector' limit 1"
    )
    if schema is None:
        return
    await conn.set_type_codec(
        "vector", schema=schema, encoder=_encode, decoder=_decode, format="binary"
    )
