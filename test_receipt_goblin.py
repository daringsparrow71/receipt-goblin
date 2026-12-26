from receipt_goblin import iban_valid, clabe_valid, validate_payment_ref, followup, delivery_receipt, verify_receipt
def test_iban():
    assert iban_valid("ES91 2100 0418 4502 0005 1332") is True
    assert iban_valid("ES91 2100 0418 4502 0005 1333") is False
    assert iban_valid("GB29 NWBK 6016 1331 9268 19") is True
def test_clabe():
    assert clabe_valid("002010077777777771") is True
    assert clabe_valid("002010077777777772") is False
def test_followup_blocks_bad_ref():
    o = followup("en", "Demo", "INV-1", "$10", "2026-12-01", "002010077777777772")
    assert o["payment_ref_included"] is False and o["payment_ref_check"]["valid"] is False
    o2 = followup("es", "Demo", "INV-1", "$10", "2026-12-01", "002010077777777771")
    assert o2["payment_ref_included"] is True
def test_receipt():
    r = delivery_receipt(b"abc", "INV-1", "2026-12-26")
    assert verify_receipt(b"abc", r) and not verify_receipt(b"abd", r)
