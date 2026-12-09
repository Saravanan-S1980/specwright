"""Scripted models, the scripted server and the public demo. Session 30, ADR 0044.

This used to live in tests/. The public demo runs it on Render, and a deployed service should run app code that installs
without the test extras, so it is here. Nothing in the product imports this package: only the demo server, the browser-test
server and the tests do.

  replay.py           scripted models that replay saved eval runs (no key, no network)
  fakes.py            stand-ins for Voyage and the context call
  scripted_server.py  the real API with those models, for the browser tests (localhost only, refuses without a flag)
  server.py           the public demo: the same API, filled from saved runs, locked and read only
"""
