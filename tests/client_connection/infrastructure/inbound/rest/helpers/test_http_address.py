"""HTTP_ADDR: the listen address, in the format of dynamics_microservice (ported from `old/tests/test_http_addr.py`)."""
import pytest

from client_connection.infrastructure.inbound.rest.helpers.http_address import HttpAddress


@pytest.mark.parametrize(
    "address_text, expected",
    [
        ("", ("0.0.0.0", 7998)),
        ("   ", ("0.0.0.0", 7998)),
        (":30003", ("0.0.0.0", 30003)),
        ("127.0.0.1:8080", ("127.0.0.1", 8080)),
        ("0.0.0.0:7998", ("0.0.0.0", 7998)),
        ("7998", ("0.0.0.0", 7998)),
        ("[::1]:9000", ("::1", 9000)),
        (" :31003 ", ("0.0.0.0", 31003)),
    ],
)
def test_parse_http_addr(address_text, expected):
    assert HttpAddress.parse(address_text).as_tuple() == expected


@pytest.mark.parametrize("address_text", [":abc", "host:", ":0", ":70000", "localhost"])
def test_parse_http_addr_refuses_a_wrong_address(address_text):
    with pytest.raises(ValueError):
        HttpAddress.parse(address_text)


def test_the_default_is_every_interface_on_7998():
    assert HttpAddress() == HttpAddress("0.0.0.0", 7998)
