# Contributing to KAIROVA

1. Open an issue describing the bug or idea.
2. Fork the repository and create a branch.
3. Run `./install.sh`, make a small focused change and add a test.
4. Run the tests:

       for f in tests/test_*.py; do PYTHONPATH=. .venv/bin/python "$f" || break; done

5. Open a pull request explaining what changed and why.

Never commit `.env`, `config/`, keys, tokens or databases.
The traceback "Chat generation failed" during tests is expected.
