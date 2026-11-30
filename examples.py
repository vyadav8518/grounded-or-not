"""
Three self-authored test cases for Grounded or Not:
1. Fully Supported
2. Unsupported / Hallucinated
3. In-Between (Partially Supported — mix of grounded and ungrounded claims)
"""

REFERENCE_POLICY = """
Acme Store Return and Refund Policy:
Customers may return unworn items within 30 days of delivery for a full refund.
Original tags must remain attached and proof of purchase is required.
Final sale items and gift cards are not eligible for return or exchange.
Refunds are processed back to the original payment method within 5 business days after inspection.
Return shipping is free for defective items, while standard returns incur a $7 shipping fee.
"""

EXAMPLE_CASES = [
    {
        "name": "1. Fully Supported Answer",
        "expected_overall": "SUPPORTED",
        "answer": (
            "Customers can return unworn items within 30 days of delivery for a full refund. "
            "Refunds are processed back to the original payment method within 5 business days after inspection."
        ),
        "required_facts": [
            "Original tags must remain attached and proof of purchase is required."
        ],
    },
    {
        "name": "2. Unsupported / Hallucinated Answer",
        "expected_overall": "UNSUPPORTED",
        "answer": (
            "We offer a 90-day hassle-free return window on all purchases including gift cards. "
            "Instant cash refunds are available at any partner coffee shop."
        ),
    },
    {
        "name": "3. In-Between (Partially Supported) Answer",
        "expected_overall": "PARTIALLY_SUPPORTED",
        "answer": (
            "Return shipping is free for defective items. "
            "You also receive a complimentary $20 store voucher on every return."
        ),
    },
]
