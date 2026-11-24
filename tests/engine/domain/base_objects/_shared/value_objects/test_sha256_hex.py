"""T-09.7: the base of the hash values (base_objects/_shared/value_objects/sha256_hex): 64 lower-case hex characters, nothing else."""
import dataclasses
import hashlib

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.sha256_hex import Sha256Hex


class Named(Sha256Hex):
    label = "The thing hash"


class TestSha256Hex:
    def test_a_real_digest_is_accepted(self):
        digest = hashlib.sha256(b"x").hexdigest()
        assert Sha256Hex(digest).value == digest and Named("0" * 64).value == "0" * 64

    @pytest.mark.parametrize(
        "refused_hash",
        [
            "",
            "0" * 63,
            "0" * 65,
            "A" * 64,
            "g" * 64,
            " " + "0" * 63,
            "0" * 64 + chr(10),
            None,
            12,
            b"0" * 64,
        ],
    )
    def test_anything_else_is_refused_and_the_message_names_the_value(self, refused_hash):
        with pytest.raises(
            InvalidValue,
            match="The thing hash must be a SHA-256 in 64 lower-case hex characters",
        ):
            Named(refused_hash)

    def test_it_is_immutable_and_compares_by_value(self):
        assert Named("a" * 64) == Named("a" * 64) and Named("a" * 64) != Named("b" * 64)
        with pytest.raises(dataclasses.FrozenInstanceError):
            Named("a" * 64).value = "b" * 64
