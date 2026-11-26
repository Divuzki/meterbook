# Meterbook
Trace October's synthetic $218.01 invoice to four invoice lines. The export includes a duplicate, a late credit, an untagged charge and a shared reservation.

## Run
With Python 3.12+ and Node 22, run `pip install -r requirements.txt`, `python meterbook.py`, `npm install`, then `npm run dev`. Switch the GPU allocation rule and inspect the per-line differences. Run `python -m unittest` to verify reconciliation.

## Decision record
Store integer cents. Floor each team's weighted share, then distribute the remaining cents by descending fractional remainder and team name. Replaying against the same rule ID refuses to overwrite a different result. Use a fresh output directory for another invoice snapshot.

## Benchmark
`python meterbook.py --benchmark` generates one million synthetic lines, writes Parquet and reads the row count and amount. The timer starts after CSV generation and includes hashing, CSV import, Parquet encoding, deduplication, identifier validation and aggregation. This measures the import path only.

Incremental imports are keyed by the source file hash. The initial invoice and the subsequent credit arrive as separate immutable partitions. Repeating a batch skips conversion. Overlapping batches deduplicate exact rows and reject inconsistent identifiers.

## Recorded replay
The [million-row import](benchmark.json) took 1.71 seconds on the recorded Windows machine. The October fixture is a separate reconciliation scenario. Compare [equal split](public/v1.json) and [measured usage](public/v2.json): Search's GPU allocation changes from $50.01 to $30.00. The total remains $218.01.
