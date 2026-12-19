import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orbitpay.agent import parse_intent


def test_escrow_intent_en():
    p = parse_intent("pay Alice 25 ORBIT for the logo design, escrow until she confirms delivery")
    assert p.payee == "Alice"
    assert p.amount == "25"
    assert p.asset == "ORBIT"
    assert p.escrow is True
    assert p.ready


def test_direct_payment():
    p = parse_intent("pay Bob 10 XLM")
    assert p.payee == "Bob"
    assert p.amount == "10"
    assert p.asset == "XLM"
    assert p.escrow is False
    assert p.ready


def test_split():
    p = parse_intent("split 30 ORBIT between Bob and Carol")
    assert p.splits == [{"payee": "Bob", "amount": "15"}, {"payee": "Carol", "amount": "15"}]
    assert p.ready


def test_chinese_intent():
    p = parse_intent("付给小明 50 ORBIT 用于设计费，托管到确认收货")
    assert p.payee == "小明"
    assert p.amount == "50"
    assert p.escrow is True


def test_missing_fields_flagged_not_guessed():
    p = parse_intent("pay someone somehow")
    assert not p.ready
    assert "amount" in p.needs_confirmation


def test_zero_amount_flagged():
    p = parse_intent("pay Alice 0 ORBIT")
    assert not p.ready
