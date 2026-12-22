# Tests

Nothing here talks to the real services: the function runs against a fake database, a fake Claude and a fake speech-to-text.

```
node tools/build.mjs                    # after changing src/api.ts or model/library.mjs
tests/serve.sh bg                       # needs deno and python3
python3 tests/api_test.py bg            # server: pipeline, citations, limits, couples, admin, failures
python3 tests/e2e.py                    # browser (needs playwright + chromium): the whole flow with a fake microphone
tests/serve.sh inline && python3 tests/api_test.py inline   # the same server without background jobs
node tools/verify-citations.mjs         # checks the library's citations against Crossref (needs network)
```
