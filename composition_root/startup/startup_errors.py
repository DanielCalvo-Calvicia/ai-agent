# Used by: `StartupReport`; the tests also use it.
# Path: composition_root/startup/startup_report.py
# Used for: The service cannot start: a thing it cannot work without is missing (the `default` profile).
class StartupError(RuntimeError):
    """The service cannot start: a thing it cannot work without is missing (the `default` profile). The message says what and where to look."""
