"""SMS Parser test suite — 50+ test cases covering all banks and edge cases.

Tests follow TDD: fixtures written first, parser built to pass them.
Each test asserts correct type, amount, currency, and confidence >= threshold.
"""

from decimal import Decimal
from pathlib import Path

import pytest

from app.parser.base import ParseResult
from app.parser.currency import clean_amount, extract_amount_from_text, normalize_currency
from app.parser.regex_parser import RegexParser, reload_templates

FIXTURES_DIR = Path(__file__).parent / "fixtures"


# --- Currency utility tests ---


class TestCurrencyNormalization:
    """Tests for currency detection and normalization."""

    def test_rupee_symbol(self) -> None:
        """₹ should normalize to INR."""
        assert normalize_currency("₹500") == "INR"

    def test_rs_dot(self) -> None:
        """Rs. should normalize to INR."""
        assert normalize_currency("Rs.500") == "INR"

    def test_rs_no_dot(self) -> None:
        """Rs should normalize to INR."""
        assert normalize_currency("Rs 500") == "INR"

    def test_inr_text(self) -> None:
        """INR should normalize to INR."""
        assert normalize_currency("INR 500") == "INR"

    def test_rupees_word(self) -> None:
        """Rupees should normalize to INR."""
        assert normalize_currency("Rupees 500") == "INR"

    def test_no_currency_defaults_inr(self) -> None:
        """No currency indicator defaults to INR."""
        assert normalize_currency("500 debited") == "INR"


class TestCleanAmount:
    """Tests for amount string parsing."""

    def test_simple_amount(self) -> None:
        """Plain decimal number."""
        assert clean_amount("500.00") == Decimal("500.00")

    def test_comma_separated(self) -> None:
        """Western comma-separated number."""
        assert clean_amount("1,234.56") == Decimal("1234.56")

    def test_indian_numbering(self) -> None:
        """Indian comma notation: 1,23,456.78."""
        assert clean_amount("1,23,456.78") == Decimal("123456.78")

    def test_large_indian_number(self) -> None:
        """Large Indian format: 2,34,567.89."""
        assert clean_amount("2,34,567.89") == Decimal("234567.89")

    def test_with_rupee_symbol(self) -> None:
        """Amount prefixed with ₹."""
        assert clean_amount("₹15,000.00") == Decimal("15000.00")

    def test_with_rs_dot(self) -> None:
        """Amount prefixed with Rs."""
        assert clean_amount("Rs.2500.00") == Decimal("2500.00")

    def test_empty_string(self) -> None:
        """Empty string returns None."""
        assert clean_amount("") is None

    def test_none_input(self) -> None:
        """None-like empty returns None."""
        assert clean_amount("  ") is None

    def test_no_decimals(self) -> None:
        """Whole number without decimals."""
        assert clean_amount("10000") == Decimal("10000")

    def test_zero(self) -> None:
        """Zero amount."""
        assert clean_amount("0.00") == Decimal("0.00")

    def test_very_small(self) -> None:
        """Very small amount (SMS charges)."""
        assert clean_amount("0.50") == Decimal("0.50")


class TestExtractAmountFromText:
    """Tests for extracting amounts from free text."""

    def test_rs_amount(self) -> None:
        """Extract Rs. amount from sentence."""
        assert extract_amount_from_text("debited Rs.2500.00 from") == Decimal("2500.00")

    def test_rupee_symbol(self) -> None:
        """Extract ₹ amount."""
        assert extract_amount_from_text("paid ₹150 to merchant") == Decimal("150")

    def test_no_amount(self) -> None:
        """No monetary amount in text."""
        assert extract_amount_from_text("Your OTP is 456789") is None


# --- Regex Parser Tests ---


@pytest.fixture()
def parser() -> RegexParser:
    """Provide a fresh RegexParser instance with reloaded templates."""
    reload_templates()
    return RegexParser()


def _load_fixture_lines(filename: str) -> list[str]:
    """Load non-empty lines from a fixture file."""
    filepath = FIXTURES_DIR / filename
    return [
        line.strip()
        for line in filepath.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


# --- HDFC Tests ---


class TestHDFCParser:
    """Tests for HDFC bank SMS parsing."""

    def test_hdfc_upi_debit(self, parser: RegexParser) -> None:
        """HDFC UPI debit with merchant and ref."""
        sms = "Rs.2500.00 debited from A/c **1234 on 15-01-25 to VPA swiggy@icici (UPI Ref No 501234567890). If not done by u, call 1800202333."
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "debit"
        assert result.amount == Decimal("2500.00")
        assert result.account_number == "XX1234"
        assert result.bank_name == "HDFC"
        assert result.currency == "INR"
        assert result.confidence_score >= 0.75

    def test_hdfc_neft_credit(self, parser: RegexParser) -> None:
        """HDFC NEFT credit with balance."""
        sms = "Rs 15,000.00 credited to your A/c XX1234 on 20-01-25 by NEFT-SBIN0001234-JOHN DOE. Avl bal: Rs 45,230.50."
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "credit"
        assert result.amount == Decimal("15000.00")
        assert result.balance_after == Decimal("45230.50")
        assert result.confidence_score >= 0.75

    def test_hdfc_amazon_debit(self, parser: RegexParser) -> None:
        """HDFC debit towards Amazon Pay."""
        sms = "Your A/c XX5678 is debited for Rs.499.00 on 05-02-25 towards Amazon Pay. Avl Bal Rs.12,345.67"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "debit"
        assert result.amount == Decimal("499.00")
        assert result.account_number == "XX5678"
        assert result.confidence_score >= 0.75

    def test_hdfc_large_credit(self, parser: RegexParser) -> None:
        """HDFC large IMPS credit with Indian numbering."""
        sms = "Rs.1,23,456.78 credited to A/c **9876 on 10-02-25. IMPS Ref 402312345678. Avl Bal Rs.2,34,567.89"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "credit"
        assert result.amount == Decimal("123456.78")
        assert result.balance_after == Decimal("234567.89")
        assert result.confidence_score >= 0.75

    def test_hdfc_flipkart_debit(self, parser: RegexParser) -> None:
        """HDFC alert-style debit at Flipkart."""
        sms = "Alert: Rs.8,999.00 has been debited from your HDFC Bank A/c **4321 for purchase at Flipkart. Avl bal: Rs.23,456.00"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "debit"
        assert result.amount == Decimal("8999.00")
        assert result.confidence_score >= 0.75

    def test_hdfc_small_upi_debit(self, parser: RegexParser) -> None:
        """HDFC small UPI payment to Paytm."""
        sms = "Rs.50.00 debited from A/c XX1234 towards UPI-Paytm-paytm@ybl. UPI Ref: 503456789012. Balance: Rs.9,876.54"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "debit"
        assert result.amount == Decimal("50.00")
        assert result.confidence_score >= 0.75

    def test_hdfc_transfer(self, parser: RegexParser) -> None:
        """HDFC money transfer between accounts."""
        sms = "Money Transfer: Rs 25,000.00 transferred from A/c XX1234 to A/c XX5678 on 12-02-25. Available balance Rs.1,00,000.00"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "transfer"
        assert result.amount == Decimal("25000.00")
        assert result.balance_after == Decimal("100000.00")
        assert result.confidence_score >= 0.75

    def test_hdfc_credit_card(self, parser: RegexParser) -> None:
        """HDFC credit card usage at Netflix."""
        sms = "Your HDFC Bank Credit Card XX9876 has been used for Rs.3,499.00 at Netflix on 2025-01-28."
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "debit"
        assert result.amount == Decimal("3499.00")
        assert "Netflix" in (result.merchant or "")
        assert result.confidence_score >= 0.75

    def test_hdfc_refund(self, parser: RegexParser) -> None:
        """HDFC refund/reversal."""
        sms = "Refund of Rs.1,299.00 processed to your A/c XX1234 on 18-01-25. Updated Bal: Rs.34,567.89. Ref: REF20250118001"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.type == "reversal"
        assert result.amount == Decimal("1299.00")
        assert result.confidence_score >= 0.75

    def test_hdfc_low_balance_alert(self, parser: RegexParser) -> None:
        """HDFC low balance alert — not a transaction, should be low confidence."""
        sms = "HDFC Bank: Low balance alert. Your A/c XX1234 balance is Rs.500.00 as on 25-01-25."
        result = parser.parse(sms, sender="VM-HDFCBK")
        # This is not a transaction, parser should not confidently classify it
        assert result.confidence_score < 0.75


# --- SBI Tests ---


class TestSBIParser:
    """Tests for SBI bank SMS parsing."""

    def test_sbi_transfer_debit(self, parser: RegexParser) -> None:
        """SBI debit transfer to person."""
        sms = "Your a/c no. XX1234 is debited for Rs 5,000.00 on 15Jan25 transfer to Mr RAHUL KUMAR Ref No 123456789012. Available Bal is Rs 25,430.50-SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "debit"
        assert result.amount == Decimal("5000.00")
        assert result.bank_name == "SBI"
        assert result.confidence_score >= 0.75

    def test_sbi_neft_credit(self, parser: RegexParser) -> None:
        """SBI NEFT credit."""
        sms = "Your SBI a/c XX5678 credited by Rs.12,500.00 on 20Jan25. NEFT:HDFC0001234:PRIYA SHARMA. Avl Bal Rs.67,890.12-SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "credit"
        assert result.amount == Decimal("12500.00")
        assert result.confidence_score >= 0.75

    def test_sbi_zomato_debit(self, parser: RegexParser) -> None:
        """SBI debit for Zomato."""
        sms = "Dear Customer, Rs.899.00 debited from your a/c XX9876 for Zomato on 05Feb25 (Ref no 501234567890). Avl Bal: Rs.15,678.00-SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "debit"
        assert result.amount == Decimal("899.00")
        assert result.confidence_score >= 0.75

    def test_sbi_rtgs_credit(self, parser: RegexParser) -> None:
        """SBI large RTGS credit."""
        sms = "Rs.2,50,000.00 credited to your a/c XX1234 on 10Feb25 thru RTGS. IFSC:UTIB0001234. Avl Bal Rs.3,50,000.00-SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "credit"
        assert result.amount == Decimal("250000.00")
        assert result.confidence_score >= 0.75

    def test_sbi_upi_debit(self, parser: RegexParser) -> None:
        """SBI UPI debit."""
        sms = "SBI: Rs 450.00 debited from A/c XX4321 on 12Feb25 for UPI to swiggy@axl. UPI Ref: 503456789012. If not u, call 1800111109."
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "debit"
        assert result.amount == Decimal("450.00")
        assert result.confidence_score >= 0.75

    def test_sbi_upi_sent(self, parser: RegexParser) -> None:
        """SBI UPI sent."""
        sms = "SBI UPI: Rs.1,500.00 sent from your a/c XX1234 to 9876543210@ybl on 18Feb25. UPI Ref: 504567890123. Avl Bal: Rs.45,000.00"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "debit"
        assert result.amount == Decimal("1500.00")
        assert result.confidence_score >= 0.75

    def test_sbi_imps_credit(self, parser: RegexParser) -> None:
        """SBI IMPS credit from marketplace."""
        sms = "Rs 7,500.00 received in your SBI a/c XX5678 from AMZN MARKETPLACE via IMPS Ref 402312345679 on 22Feb25. Bal: Rs.52,500.00"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "credit"
        assert result.amount == Decimal("7500.00")
        assert result.confidence_score >= 0.75

    def test_sbi_bill_payment(self, parser: RegexParser) -> None:
        """SBI electricity bill payment."""
        sms = "Your SBI a/c XX9876 debited Rs.3,999.00 for Electricity Bill Payment to TATA POWER on 25Feb25. Ref: BILLTATA0225. Bal Rs.11,679.00"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "debit"
        assert result.amount == Decimal("3999.00")
        assert result.confidence_score >= 0.75

    def test_sbi_reversal(self, parser: RegexParser) -> None:
        """SBI reversal/refund."""
        sms = "Reversal: Rs.899.00 credited to your a/c XX9876 on 28Feb25. Original ref: 501234567890. Updated balance Rs.16,577.00-SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "reversal"
        assert result.amount == Decimal("899.00")
        assert result.confidence_score >= 0.75

    def test_sbi_salary_credit(self, parser: RegexParser) -> None:
        """SBI salary credit."""
        sms = "SBI ALERT: Salary of Rs.85,000.00 credited to your a/c XX1234 on 01Mar25. Avl Bal Rs.1,30,000.00. -SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.type == "credit"
        assert result.amount == Decimal("85000.00")
        assert result.confidence_score >= 0.75


# --- ICICI Tests ---


class TestICICIParser:
    """Tests for ICICI bank SMS parsing."""

    def test_icici_uber_debit(self, parser: RegexParser) -> None:
        """ICICI debit for Uber."""
        sms = "ICICI Bank Acct XX1234 debited Rs.1,200.00 on 15-Jan-25; Uber India credited. UPI:501234567890. Call 02225693800 to report."
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "debit"
        assert result.amount == Decimal("1200.00")
        assert result.bank_name == "ICICI"
        assert result.confidence_score >= 0.75

    def test_icici_neft_credit(self, parser: RegexParser) -> None:
        """ICICI NEFT credit."""
        sms = "Rs.30,000.00 credited to ICICI Bank Acct XX5678 on 20-Jan-25 from JOHN DOE (NEFT: SBIN0001234). Avl Bal: Rs.1,45,000.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "credit"
        assert result.amount == Decimal("30000.00")
        assert result.confidence_score >= 0.75

    def test_icici_credit_card(self, parser: RegexParser) -> None:
        """ICICI credit card usage."""
        sms = "Your ICICI Bank Credit Card XX9876 was used for Rs.5,999.00 at Flipkart on 25-Jan-25. Avl Limit: Rs.2,44,001.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "debit"
        assert result.amount == Decimal("5999.00")
        assert result.confidence_score >= 0.75

    def test_icici_bigbasket_debit(self, parser: RegexParser) -> None:
        """ICICI debit for BigBasket."""
        sms = "ICICI Bank: Rs.750.00 debited from Acct XX1234 on 05-Feb-25 to BigBasket (UPI Ref 503456789012). Avl bal Rs.23,456.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "debit"
        assert result.amount == Decimal("750.00")
        assert result.confidence_score >= 0.75

    def test_icici_transfer(self, parser: RegexParser) -> None:
        """ICICI internal transfer."""
        sms = "Rs 2,500.00 transferred from your ICICI Bank Acct XX1234 to Acct XX4321 on 10-Feb-25. Avl Bal: Rs.20,956.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "transfer"
        assert result.amount == Decimal("2500.00")
        assert result.confidence_score >= 0.75

    def test_icici_imps_credit(self, parser: RegexParser) -> None:
        """ICICI IMPS credit."""
        sms = "ICICI Bank Acct XX5678 credited Rs.15,000.00 on 15-Feb-25. IMPS from PRIYA SHARMA (Ref 402312345678). Balance: Rs.1,60,000.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "credit"
        assert result.amount == Decimal("15000.00")
        assert result.confidence_score >= 0.75

    def test_icici_spotify_debit(self, parser: RegexParser) -> None:
        """ICICI Spotify subscription debit."""
        sms = "Rs.199.00 debited from ICICI Bank Acct XX1234 for Spotify subscription on 18-Feb-25. Ref: SPO20250218. Bal: Rs.20,757.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "debit"
        assert result.amount == Decimal("199.00")
        assert result.confidence_score >= 0.75

    def test_icici_refund(self, parser: RegexParser) -> None:
        """ICICI refund from Flipkart."""
        sms = "ICICI Bank: Refund of Rs.5,999.00 credited to Acct XX9876 on 22-Feb-25. Merchant: Flipkart. Ref: REF20250222001"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "reversal"
        assert result.amount == Decimal("5999.00")
        assert result.confidence_score >= 0.75

    def test_icici_ola_debit(self, parser: RegexParser) -> None:
        """ICICI Ola ride debit."""
        sms = "Your ICICI Bank Acct XX1234 debited Rs.2,000.00 for Ola ride on 25-Feb-25. UPI Ref: 504567890124. Avl Bal Rs.18,757.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "debit"
        assert result.amount == Decimal("2000.00")
        assert result.confidence_score >= 0.75

    def test_icici_emi_debit(self, parser: RegexParser) -> None:
        """ICICI EMI debit."""
        sms = "ICICI Bank: EMI of Rs.8,333.00 debited from Acct XX4321 on 01-Mar-25. Loan Ref: LN123456. Balance Rs.41,667.00"
        result = parser.parse(sms, sender="VM-ICICIB")
        assert result.type == "debit"
        assert result.amount == Decimal("8333.00")
        assert result.confidence_score >= 0.75


# --- Axis Tests ---


class TestAxisParser:
    """Tests for Axis bank SMS parsing."""

    def test_axis_upi_debit(self, parser: RegexParser) -> None:
        """Axis UPI debit with ref in path format."""
        sms = "Rs.3,500.00 debited from Axis Bank A/c no. XX1234 on 15-01-2025. UPI/P2M/501234567890/Swiggy. Bal: Rs.45,678.90"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "debit"
        assert result.amount == Decimal("3500.00")
        assert result.bank_name == "Axis"
        assert result.confidence_score >= 0.75

    def test_axis_neft_credit(self, parser: RegexParser) -> None:
        """Axis NEFT credit."""
        sms = "Axis Bank A/c XX5678: Rs.20,000.00 credited on 20-01-2025 by NEFT from RAHUL KUMAR (HDFC0001234). Available balance: Rs.1,20,000.00"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "credit"
        assert result.amount == Decimal("20000.00")
        assert result.confidence_score >= 0.75

    def test_axis_amazon_debit(self, parser: RegexParser) -> None:
        """Axis debit at Amazon."""
        sms = "Your Axis Bank A/c XX9876 debited for Rs.1,499.00 at Amazon on 25-01-2025. Avl Bal Rs.33,456.00"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "debit"
        assert result.amount == Decimal("1499.00")
        assert result.confidence_score >= 0.75

    def test_axis_imps_credit(self, parser: RegexParser) -> None:
        """Axis IMPS credit from company."""
        sms = "Rs 50,000.00 credited to your Axis Bank A/c XX1234 on 01-02-2025. IMPS from ACME CORP (Ref 402312345678). Balance Rs.95,678.90"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "credit"
        assert result.amount == Decimal("50000.00")
        assert result.confidence_score >= 0.75

    def test_axis_dunzo_debit(self, parser: RegexParser) -> None:
        """Axis debit for Dunzo delivery."""
        sms = "Axis Bank: Rs.650.00 debited from A/c XX4321 for Dunzo delivery on 05-02-2025. UPI Ref: 503456789012. Bal Rs.12,345.00"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "debit"
        assert result.amount == Decimal("650.00")
        assert result.confidence_score >= 0.75

    def test_axis_transfer(self, parser: RegexParser) -> None:
        """Axis internal transfer."""
        sms = "Transfer of Rs.10,000.00 from Axis Bank A/c XX1234 to A/c XX5678 on 10-02-2025. Updated Bal: Rs.85,678.90"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "transfer"
        assert result.amount == Decimal("10000.00")
        assert result.confidence_score >= 0.75

    def test_axis_netflix_debit(self, parser: RegexParser) -> None:
        """Axis Netflix subscription."""
        sms = "Axis Bank A/c XX9876: Rs.999.00 debited for Netflix subscription on 15-02-2025. Ref: NFLX0225. Balance: Rs.32,457.00"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "debit"
        assert result.amount == Decimal("999.00")
        assert result.confidence_score >= 0.75

    def test_axis_refund(self, parser: RegexParser) -> None:
        """Axis Amazon refund."""
        sms = "Refund: Rs.1,499.00 has been credited to your Axis Bank A/c XX9876 on 18-02-2025. Amazon Ref: AMZ20250218. Bal: Rs.33,956.00"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "reversal"
        assert result.amount == Decimal("1499.00")
        assert result.confidence_score >= 0.75

    def test_axis_petrol_debit(self, parser: RegexParser) -> None:
        """Axis petrol purchase."""
        sms = "Axis Bank: Rs.4,500.00 debited from A/c XX1234 for Petrol at HP FUEL STN on 22-02-2025. Bal: Rs.81,178.90"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "debit"
        assert result.amount == Decimal("4500.00")
        assert result.confidence_score >= 0.75

    def test_axis_salary(self, parser: RegexParser) -> None:
        """Axis salary credit."""
        sms = "Axis Bank Salary Alert: Rs.75,000.00 credited to A/c XX4321 on 01-03-2025. Avl Balance: Rs.87,345.00"
        result = parser.parse(sms, sender="VM-AXISBK")
        assert result.type == "credit"
        assert result.amount == Decimal("75000.00")
        assert result.confidence_score >= 0.75


# --- Edge Case Tests ---


class TestEdgeCases:
    """Tests for non-transaction SMS and edge cases."""

    def test_otp_message(self, parser: RegexParser) -> None:
        """OTP messages should not be classified as transactions."""
        sms = "Your OTP for login is 456789. Do not share with anyone. -HDFC Bank"
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.confidence_score < 0.75

    def test_statement_notification(self, parser: RegexParser) -> None:
        """Statement ready notification — not a transaction."""
        sms = "Dear Customer, your HDFC Bank Credit Card statement for Jan 2025 is ready. Log in to view."
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.confidence_score < 0.75

    def test_promotional_sms(self, parser: RegexParser) -> None:
        """Promotional SMS — not a transaction."""
        sms = "PROMO: Get 10% cashback on all Swiggy orders using HDFC Bank cards. T&C apply. Offer valid till 28Feb."
        result = parser.parse(sms, sender="VM-HDFCBK")
        assert result.confidence_score < 0.75

    def test_zero_balance(self, parser: RegexParser) -> None:
        """Zero balance alert — not a standard transaction."""
        sms = "Balance in your A/c XX1234 is Rs.0.00 as on 25-01-25. -SBI"
        result = parser.parse(sms, sender="AM-SBIINB")
        assert result.confidence_score < 0.75

    def test_very_small_amount(self, parser: RegexParser) -> None:
        """Very small SMS charges debit."""
        sms = "Rs.0.50 debited from A/c XX1234 for SMS charges on 01-02-25. Bal: Rs.999.50"
        result = parser.parse(sms)
        assert result.amount == Decimal("0.50")

    def test_wallet_load(self, parser: RegexParser) -> None:
        """Wallet loading — should be detectable."""
        sms = "Your Paytm Wallet is loaded with Rs.500.00. Wallet Bal: Rs.1,250.00"
        result = parser.parse(sms)
        assert result.amount == Decimal("500.00")

    def test_phonepe_payment(self, parser: RegexParser) -> None:
        """PhonePe payment without bank prefix."""
        sms = "PhonePe: You paid Rs.150 to Chai Point. UPI Ref: 505678901234"
        result = parser.parse(sms)
        assert result.amount == Decimal("150")

    def test_fd_maturity(self, parser: RegexParser) -> None:
        """FD maturity notice — not a transaction."""
        sms = "Dear Customer your FD of Rs.5,00,000 maturing on 15-Mar-25 has been renewed. -ICICI"
        result = parser.parse(sms, sender="VM-ICICIB")
        # FD maturity is not a regular transaction
        assert result.confidence_score < 0.75

    def test_atm_withdrawal(self, parser: RegexParser) -> None:
        """ATM cash withdrawal."""
        sms = "ATM Cash Withdrawal: Rs.10,000 from your A/c XX1234 at SBI ATM BR0045 on 20-Feb-25. Avl Bal Rs.15,000.00"
        result = parser.parse(sms)
        assert result.type == "debit"
        assert result.amount == Decimal("10000")

    def test_reversal_with_merchant(self, parser: RegexParser) -> None:
        """Reversal with merchant name."""
        sms = "Reversed: Rs.1,200 credited back to A/c XX5678. Ref 501234567890. Merchant: Uber India. Bal: Rs.45,678.00"
        result = parser.parse(sms)
        assert result.type == "reversal"
        assert result.amount == Decimal("1200")

    def test_no_sender_hdfc_detection(self, parser: RegexParser) -> None:
        """Detect HDFC from SMS text when no sender provided."""
        sms = "Your HDFC Bank Credit Card XX9876 has been used for Rs.3,499.00 at Netflix on 2025-01-28."
        result = parser.parse(sms, sender=None)
        assert result.bank_name == "HDFC"
        assert result.amount == Decimal("3499.00")

    def test_parse_result_needs_review_true(self) -> None:
        """ParseResult.needs_review should be True when confidence < 0.75."""
        result = ParseResult(raw_sms="test", confidence_score=0.5)
        assert result.needs_review is True

    def test_parse_result_needs_review_false(self) -> None:
        """ParseResult.needs_review should be False when confidence >= 0.75."""
        result = ParseResult(raw_sms="test", confidence_score=0.80)
        assert result.needs_review is False

    def test_confidence_cap_no_amount(self) -> None:
        """Confidence should be capped at 0.30 when amount is None."""
        result = ParseResult(raw_sms="test", confidence_score=0.90, amount=None)
        result.apply_confidence_caps()
        assert result.confidence_score <= 0.30

    def test_confidence_cap_unknown_type(self) -> None:
        """Confidence should be capped at 0.20 when type is unknown."""
        result = ParseResult(
            raw_sms="test",
            confidence_score=0.90,
            type="unknown",
            amount=Decimal("100"),
        )
        result.apply_confidence_caps()
        assert result.confidence_score <= 0.20
