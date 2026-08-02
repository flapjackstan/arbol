"""Keep pytest from collecting inside ``tests/data``.

``sample_tree`` deliberately contains files named ``test_*.py`` so it looks
like a realistic project to render. They are fixture content, not tests, and
pytest would otherwise collect and report them as part of the suite.
"""

collect_ignore_glob = ["data/*"]
