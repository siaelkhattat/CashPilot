# Local data directories

- `raw/`: immutable API downloads and provenance manifests.
- `processed/`: reproducible normalized or aggregated extracts.
- `quarantine/`: rejected source rows with explicit reasons.

Contents are ignored by Git except placeholder files. Run `cashpilot-acquire` to obtain
the unrestricted official data. Never place private or restricted financial data here.

