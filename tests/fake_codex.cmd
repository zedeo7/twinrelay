@echo off
if defined TWINRELAY_TEST_PYTHON (
  "%TWINRELAY_TEST_PYTHON%" "%~dp0fake_codex.py" %*
) else (
  python "%~dp0fake_codex.py" %*
)
