"""Shared setup of the tests of the new code (T-09.13).

Only what the domain tests need: nothing about the environment, the configuration source or `old/`. The domain imports
nothing outside itself, so there is nothing to install here. The tests of the previous code are in `old/tests/` as a
reference of behaviours to preserve; they are not collected (`old/` has no importable package) and never imported.
"""
