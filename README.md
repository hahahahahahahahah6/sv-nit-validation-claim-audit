# El Salvador NIT claim audit

This tool compares selected documentation statements about the El Salvador taxpayer identifier with static Python call evidence. It does not execute the inspected project or establish whether an identifier belongs to a real taxpayer. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m sv_nit_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.sv.nit` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate nit number
no nit validation
documented-sv-nit-validation-claim-false
documented-no-sv-nit-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, the identifier has 14 digits grouped 4-6-3-1: municipality code, DDMMYY date, sequence and check digit. The first digit is 0 or 1 for nationals and 9 for foreigners. Checks run in order: LENGTH, FORMAT, COMPONENT, CHECKSUM. For sequences up to 100, the old checksum uses weights 14 through 2, with the sum modulo 11 then modulo 10. For sequences above 100, the new checksum uses weights 2, 7, 6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2, with the negative sum modulo 11 then modulo 10. Compaction strips spaces and hyphens, uppercases, trims the ends and removes a leading SV prefix. The module also provides `format` to produce the grouped form. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
