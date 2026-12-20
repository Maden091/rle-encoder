from itertools import compress
from operator import ne
import os
import sys

_RE_MIN_LEN = 150_000
_PAIR_MIN_LEN = 1_024
_SINGLE_CHARS = tuple(bytes((c,)) for c in range(128))
_ONE_RUN = tuple(bytes((c, 49)) for c in range(128))


def _build_pair_table(max_run: int = 64) -> list[tuple[bytes, ...] | None]:
    """Build (byte, run_length) -> ASCII bytes LUT for lowercase a-z."""
    table: list[tuple[bytes, ...] | None] = [None] * 128
    for c in range(97, 123):
        ch = _SINGLE_CHARS[c]
        table[c] = tuple(ch + str(k).encode("ascii") for k in range(max_run + 1))
    return table


def _encode_compress(data: bytes, n: int) -> bytearray:
    """Fast zero-re RLE using memoryview + map(ne) + itertools.compress."""
    mv = memoryview(data)
    starts = list(compress(range(1, n), map(ne, mv, mv[1:])))
    if not starts:
        b0 = data[0]
        return bytearray((b0,)) + str(n).encode("ascii")

    out = bytearray()
    extend = out.extend
    one = _ONE_RUN
    pair = _build_pair_table(64) if n >= _PAIR_MIN_LEN else None

    prev = 0
    if pair is not None:
        for s in starts:
            run = s - prev
            b = data[prev]
            if run == 1 and b < 128:
                extend(one[b])
            elif run <= 64 and b < 128 and (row := pair[b]) is not None:
                extend(row[run])
            else:
                out.append(b)
                extend(str(run).encode("ascii"))
            prev = s
        run = n - prev
        b = data[prev]
        if run == 1 and b < 128:
            extend(one[b])
        elif run <= 64 and b < 128 and (row := pair[b]) is not None:
            extend(row[run])
        else:
            out.append(b)
            extend(str(run).encode("ascii"))
    else:
        for s in starts:
            run = s - prev
            b = data[prev]
            if run == 1 and b < 128:
                extend(one[b])
            else:
                out.append(b)
                extend(str(run).encode("ascii"))
            prev = s
        run = n - prev
        b = data[prev]
        if run == 1 and b < 128:
            extend(one[b])
        else:
            out.append(b)
            extend(str(run).encode("ascii"))
    return out


def _encode_regex_runs(data: bytes, n: int) -> bytearray:
    """C-speed literal run matcher for medium/long lowercase ASCII runs."""
    import re

    pattern = re.compile(b"|".join(bytes((c,)) + b"+" for c in range(97, 123)))
    pair = _build_pair_table(64)
    out = bytearray()
    extend = out.extend
    matched = 0

    for run_bytes in pattern.findall(data):
        ln = len(run_bytes)
        matched += ln
        b = run_bytes[0]
        if ln <= 64:
            extend(pair[b][ln])  # type: ignore[index]
        else:
            out.append(b)
            extend(str(ln).encode("ascii"))

    if matched != n:
        return _encode_compress(data, n)
    return out


def encode_rle(data: bytes) -> bytearray:
    """Return run-length encoded bytearray for a line of lowercase ASCII bytes."""
    n = len(data)
    if not n:
        return bytearray()

    b0 = data[0]
    if data.count(b0) == n:
        return bytearray((b0,)) + str(n).encode("ascii")

    if n >= _RE_MIN_LEN:
        stride = n >> 8
        same = 0
        total = 0
        for k in range(0, n - 1, stride):
            total += 1
            if data[k] == data[k + 1]:
                same += 1
        # Switch to literal-run regex when sampled adjacent match rate >= 82%.
        if same * 50 >= total * 41:
            return _encode_regex_runs(data, n)

    return _encode_compress(data, n)


def main() -> None:
    line = sys.stdin.buffer.readline().rstrip(b"\r\n")
    out = encode_rle(line)
    if out:
        out.append(10)
        sys.stdout.buffer.write(out)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        path = os.path.join(out_dir, "entry.txt")
        try:
            with open(path, "wb") as fh:
                fh.write(out)
        except FileNotFoundError:
            os.makedirs(out_dir, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(out)


if __name__ == "__main__":
    main()
