import pytest

from app.agent import REDEEMED_CODES, redeem_discount_code


@pytest.fixture(autouse=True)
def clean_redeemed_codes():
    """Clear the in-memory redeemed codes database before each test."""
    REDEEMED_CODES.clear()


def test_successful_redemption():
    """Verify that a valid registered user can successfully redeem a valid discount code."""
    result = redeem_discount_code(discount_code="WELCOME50", user_id="USER123")
    assert result["status"] == "success"
    assert "successfully redeemed" in result["message"]
    assert REDEEMED_CODES["WELCOME50"] == "USER123"


def test_successful_redemption_case_insensitive_and_trimmed():
    """Verify that discount codes and user IDs are case-insensitive/trimmed correctly."""
    result = redeem_discount_code(discount_code=" summer20 ", user_id=" USER456 ")
    assert result["status"] == "success"
    assert "SUMMER20" in REDEEMED_CODES
    assert REDEEMED_CODES["SUMMER20"] == "USER456"


def test_missing_user_id():
    """Verify that calling the tool with an empty user ID is blocked."""
    result = redeem_discount_code(discount_code="WELCOME50", user_id="")
    assert result["status"] == "error"
    assert "user ID is required" in result["message"]
    assert "WELCOME50" not in REDEEMED_CODES


def test_unregistered_user_id():
    """Verify that an unregistered user ID is blocked from redeeming codes."""
    result = redeem_discount_code(discount_code="WELCOME50", user_id="STRANGER999")
    assert result["status"] == "error"
    assert "not a registered user" in result["message"]
    assert "WELCOME50" not in REDEEMED_CODES


def test_invalid_discount_code():
    """Verify that an invalid discount code is blocked."""
    result = redeem_discount_code(discount_code="FAKECODE100", user_id="USER123")
    assert result["status"] == "error"
    assert "is invalid" in result["message"]
    assert "FAKECODE100" not in REDEEMED_CODES


def test_single_use_restriction():
    """Verify that a discount code can only be redeemed once."""
    # First redemption succeeds
    result1 = redeem_discount_code(discount_code="WELCOME50", user_id="USER123")
    assert result1["status"] == "success"

    # Second redemption with the same code by same user fails
    result2 = redeem_discount_code(discount_code="WELCOME50", user_id="USER123")
    assert result2["status"] == "error"
    assert "already been redeemed" in result2["message"]

    # Third redemption with the same code by a different user fails
    result3 = redeem_discount_code(discount_code="WELCOME50", user_id="USER456")
    assert result3["status"] == "error"
    assert "already been redeemed" in result3["message"]
