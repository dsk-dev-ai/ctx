# Blood port (experiment)

Experimental rewrite of `ctx` in [Blood](https://github.com/anomalyco/blood) on the
`experiment/blood-port` branch. The Python package remains the stable implementation.

## Status

Feature parity with the Python CLI for `--files`, `--stats`, `--stdout`, `-o`,
`--lang`, `--include`, `-x`, `--max-files`, `--no-gitignore`, `--no-header`,
`--clipboard`, `--version`, and `--help`. Verified against the Python output on
the same fixtures.

## Run

Install Blood v0.0.28, then from this directory:

```sh
blood test .
blood build . -o /tmp/ctx-blood
/tmp/ctx-blood . --stats
```

Or run directly:

```sh
blood run . -- . --files
blood run . -- . --stdout
```

Pass `--db DIR` on a roomy filesystem if the default `~/.cache/blood` store is
too large.
