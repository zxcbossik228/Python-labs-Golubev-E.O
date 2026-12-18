import pytest
from unittest.mock import Mock
from src.business import calculate_total, DomainError, RestaurantService
from src.api import encode_token, decode_token, hash_password, verify_password


@pytest.mark.parametrize(
    "items,total",
    [
        ([(100, 1)], 100),
        ([(350, 2), (210, 1)], 910),
        ([(99.99, 2)], 199.98),
    ],
)
def test_total_params(items, total):
    assert calculate_total(items) == total


def test_empty_total():
    with pytest.raises(DomainError):
        calculate_total([])


def test_bad_qty():
    with pytest.raises(DomainError):
        calculate_total([(100, 0)])


def test_password_hash():
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed)
    assert not verify_password("other", hashed)


def test_token():
    token = encode_token(12, "secret")
    assert decode_token(token, "secret") == 12


def test_token_tampered():
    assert decode_token("bad", "secret") is None


def test_mock_customer_missing():
    repo = Mock()
    repo.customer.return_value = None
    with pytest.raises(DomainError) as error:
        RestaurantService(repo).place_order(
            1, [{"dish_id": 2, "quantity": 1}], "Улица, 1"
        )
    assert error.value.code == "CUSTOMER_NOT_FOUND"
    repo.customer.assert_called_once_with(1)


def test_mock_empty_order():
    repo = Mock()
    repo.customer.return_value = object()
    with pytest.raises(DomainError) as error:
        RestaurantService(repo).place_order(1, [], "Улица, 1")
    assert error.value.code == "EMPTY_ORDER"


def test_mock_address():
    repo = Mock()
    repo.customer.return_value = object()
    with pytest.raises(DomainError):
        RestaurantService(repo).place_order(1, [{"dish_id": 1, "quantity": 1}], " ")
