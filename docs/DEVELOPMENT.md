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
