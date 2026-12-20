# Fastest Run-Length Encoder

Pure Python 3.13 run-length encoder that reads one line of lowercase ASCII letters from `stdin` and writes `<char><count>` runs to `stdout`.

## Run

```bash
printf 'aaabbc\n' | python3 main.py
```

If `MAKEFUN_OUTPUT_DIR` is set in the environment, the exact same output bytes are also written to `$MAKEFUN_OUTPUT_DIR/entry.txt`.

## Example

Input:

```text
aaabbc
```

Output:

```text
a3b2c1
```

Empty or newline-only input produces empty output.
