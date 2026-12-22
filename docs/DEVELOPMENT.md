# Development and offline checks

Requires Node.js 20+ and Python 3.10+. See [platform configuration](PLATFORM_CONFIGURATIONS.md)
and [Cura version differences](CURA_VERSION_DIFFERENCES.md) for platform-specific requirements.

Run the offline checks from the repository root.

```sh
node --test
python -m unittest discover -s tests -p 'test_*.py'
python scripts/privacy_check.py
```

For the optional controller, run `python tools/run_tests.py` from
`hardware/umb-controller` with a C++11 compiler available. These tests do
not operate a printer. See [tested versions](TESTED.md) for hardware results.

## Documenting a feature

Lead the [README](../README.md) with project scope and core capabilities.
Introduce specific applications only after that overview. When a feature fits an existing entry, update that link
or bullet. Give a distinct capability one short linked bullet. Reserve new
sections for changes to the main workflow.

- Put detailed setup, parameters, walkthroughs and limitations in the relevant guide.
- List commands in the [tool reference](TOOLS.md) and record release changes in the [changelog](../CHANGELOG.md).
- Put verification results and untested cases in [tested versions](TESTED.md).
- Keep safety warnings at the point where a reader might initiate a printer action.
