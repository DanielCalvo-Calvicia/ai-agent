"""T-10.9: the hash of each profile, once at start (`test_metrics_and_hash.py` of the old suite; the algorithm is `Profile.compute_hash` of the domain)."""
import copy
import re

from engine.application.services.files.config_loader import ConfigLoader
from engine.domain.operations.assembly.profile_hash_book import ProfileHashBook
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from tests.support.assembly import real_items
from tests.support.fakes import FakeConfigSource


def _book(change=None, overrides=None):
    items = real_items()
    if change:
        change(items)
    snapshot = ConfigLoader(FakeConfigSource(items)).load()
    profiles = {name: Profile.from_dict(
        declaration,
        name,
    ) for name, declaration in snapshot.profiles.items()}
    return ProfileHashBook.of(profiles, snapshot, overrides or {}), snapshot, profiles


def test_every_profile_has_a_sha256_in_hex_and_two_profiles_never_share_one():
    book, _, _ = _book()
    hashes = [book.hash_of(name) for name in book.names()]
    assert len(hashes) == 9 and all(re.fullmatch(
        "[0-9a-f]{64}",
        one_hash,
    ) for one_hash in hashes) and len(set(hashes)) == 9


def test_it_is_the_hash_of_the_domain_and_it_is_the_same_every_time():
    book, snapshot, profiles = _book()
    for name, profile in profiles.items():
        assert book.hash_of(name) == profile.compute_hash(
            snapshot.flows,
            snapshot.model_sets,
            {},
        ).value
    assert _book()[0].hash_of("special") == book.hash_of("special")


def _other_token(items):
    items["profiles"]["special"].pop("token", None)
    items["profiles"]["special"].update(token_sha256="b" * 64)


def _other_tested_date(items):
    items["profiles"]["special"].update(tested="2030-01-01")


def _other_model_set(items):
    items["profiles"]["special"].update(models="proven")


def _drop_a_step(items):
    items["flows"]["special"]["steps"].pop(3)


def _no_servers(items):
    items["profiles"]["dynamics"]["tools"].update(servers=[])


def _other_default_model(items):
    items["model_sets"]["claude_mixed"].update(default=["claude-sonnet-5-5"])


def test_a_token_changes_nothing_a_model_a_step_a_tool_or_a_prompt_changes_it():
    base = _book()[0]
    assert _book(_other_token)[0].hash_of("special") == base.hash_of("special")
    assert _book(_other_tested_date)[0].hash_of("special") == base.hash_of("special")
    assert _book(_other_model_set)[0].hash_of("special") != base.hash_of("special")
    assert _book(_drop_a_step)[0].hash_of("special") != base.hash_of("special")
    assert _book(_no_servers)[0].hash_of("dynamics") != base.hash_of("dynamics")
    assert _book(overrides={"special": {"draft_writer": PromptOverride(append="more")}})[0].hash_of("special") != base.hash_of("special")


def test_a_change_of_the_model_set_a_profile_names_changes_its_hash_and_not_the_others():
    base = _book()[0]
    changed = _book(_other_default_model)[0]
    assert changed.hash_of("special") != base.hash_of("special") and changed.hash_of("chat") == base.hash_of("chat")


def test_a_profile_that_is_not_in_the_book_has_an_empty_hash():
    assert _book()[0].hash_of("nobody") == ""
