# Contributing to Saboot

Thanks for helping make AI-agent work provable.

## Ground rules

- **Local-first forever.** No feature may require an account, a server, or
  sending user code anywhere. Network features must be opt-in and documented.
- **Zero runtime dependencies** in the core CLI (Python stdlib only).
  Adapters may add optional dependencies behind extras.
- **Every rule ships with a test** — a true positive and a false-positive guard.
- Be honest about AI assistance in your PR if the template asks; we welcome
  AI-assisted contributions that are tested and understood by their author.

## Setup

```bash
git clone https://github.com/suraj2kumar22020-png/saboot
cd saboot
PYTHONPATH=src python3 -m saboot check . --run "python3 -m pytest tests -q"
python3 -m pytest tests -q
```

## Flow

1. Pick an issue (start with `good first issue`), comment to claim it.
2. One issue = one PR, small and focused.
3. Run the tests; paste the Saboot report of your own change in the PR —
   yes, we dogfood.
4. A maintainer reviews, verifies on your branch's own tree, and merges.
   First complete, correct PR wins; if that happens to your claimed issue,
   we'll tell you immediately and offer another.

## Adding a scan rule

Rules live in `src/saboot/scan.py`. Add the pattern, a severity, and two
tests (one that must fire, one that must not). Explain the real-world incident
or reference behind the rule in your PR.
