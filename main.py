# v3: Ultra-fast zero-stdlib-py-import Python 3.13 JSONL status=="ok" aggregator.
# Combines C fastsearch sparse splitting with pre-compiled _sre POSSESSIVE_REPEAT_ONE C findall,
# PEP-659 exact-dict specialization (CALL_LIST_APPEND), C builtin_sum float fast-path, and raw fd _exit(0).

import _sre
import gc
import sys

MARKER = b'","status":"ok","amount":'

_PAT = rb'\{"category":"([^"]++)","status":"ok","amount":([^}]++)'
_SRE_CODE = [
    14, 32, 1, 40, 4294967295, 13, 13,
    123, 34, 99, 97, 116, 101, 103, 111, 114, 121, 34, 58, 34,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    16, 123, 16, 34, 16, 99, 16, 97, 16, 116, 16, 101, 16, 103, 16, 111, 16, 114, 16, 121, 16, 34, 16, 58, 16, 34,
    17, 0, 29, 6, 1, 4294967295, 20, 34, 1, 17, 1,
    16, 34, 16, 44, 16, 34, 16, 115, 16, 116, 16, 97, 16, 116, 16, 117, 16, 115, 16, 34, 16, 58, 16, 34,
    16, 111, 16, 107, 16, 34, 16, 44, 16, 34, 16, 97, 16, 109, 16, 111, 16, 117, 16, 110, 16, 116, 16, 34, 16, 58,
    17, 2, 29, 6, 1, 4294967295, 20, 125, 1, 17, 3, 1,
]
_RX_OK = (
    _sre.compile(_PAT, 0, _SRE_CODE, 2, {}, (None, None))
    if getattr(_sre, "MAGIC", 0) == 20230612
    else None
)


def aggregate_ok_records(buf: bytes) -> bytes:
    if buf.find(MARKER) < 0:
        return b""

    groups: dict[bytes, list[bytes]] = {}
    if _RX_OK is not None and len(buf) > 32768 and buf[:16384].count(MARKER) >= 28:
        for cat, amt in _RX_OK.findall(buf):
            try:
                groups[cat].append(amt)
            except KeyError:
                groups[cat] = [amt]
    else:
        parts = buf.split(MARKER)
        it = iter(parts)
        first = next(it)
        cat = first[first.rfind(34) + 1 :]
        for chunk in it:
            amt = chunk[: chunk.find(125)]
            try:
                groups[cat].append(amt)
            except KeyError:
                groups[cat] = [amt]
            cat = chunk[chunk.rfind(34) + 1 :]

    to_float = float
    c_map = map
    c_sum = sum
    c_len = len
    return b"".join([
        b"%s %d %.2f\n" % (key, c_len(vals), c_sum(c_map(to_float, vals)))
        for key in sorted(groups)
        for vals in (groups[key],)
    ])


def main() -> None:
    gc.disable()
    is_win = sys.platform == "win32"
    os_mod = __import__("nt" if is_win else "posix")
    env = os_mod.environ

    if is_win:
        in_dir = env.get("MAKEFUN_INPUT_DIR", "/input")
        out_dir = env.get("MAKEFUN_OUTPUT_DIR", "/output")
        sep = "\\"
        o_bin = os_mod.O_BINARY
    else:
        in_dir = env.get(b"MAKEFUN_INPUT_DIR", b"/input").decode()
        out_dir = env.get(b"MAKEFUN_OUTPUT_DIR", b"/output").decode()
        sep = "/"
        o_bin = 0

    in_name = os_mod.listdir(in_dir)[0]
    fd = os_mod.open(in_dir + sep + in_name, os_mod.O_RDONLY | o_bin)
    size = os_mod.fstat(fd).st_size
    buf = os_mod.read(fd, size)
    while len(buf) < size:
        buf += os_mod.read(fd, size - len(buf))
    os_mod.close(fd)

    result = aggregate_ok_records(buf)

    stem = in_name[:-3] if in_name.endswith(".in") else in_name
    out_fd = os_mod.open(
        out_dir + sep + stem + ".out",
        os_mod.O_WRONLY | os_mod.O_CREAT | os_mod.O_TRUNC | o_bin,
        0o644,
    )
    if result:
        view = memoryview(result)
        written = 0
        total = len(result)
        while written < total:
            written += os_mod.write(out_fd, view[written:])
    os_mod.close(out_fd)
    os_mod._exit(0)


if __name__ == "__main__":
    main()
