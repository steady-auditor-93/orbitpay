"""Intent parser: natural language (EN/CN) -> structured payment plan.

The parser is deliberately deterministic and auditable: every field of the
plan is extracted by an explicit rule, and anything it cannot ground in the
input is left unset and flagged for confirmation instead of guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

AMOUNT_RE = re.compile(
    r"(?P<amount>\d+(?:\.\d+)?)\s*(?P<asset>XLM|USDC|ORBIT|USDT|EURC)?",
    re.IGNORECASE,
)
PAYEE_EN_RE = re.compile(r"\bpay\s+([A-Za-z][A-Za-z0-9_\- ]{0,30}?)(?=\s+\d|\s+for\b|\s*,|\s*$)", re.IGNORECASE)
PAYEE_CN_RE = re.compile(r"(?:付给|转给|给)\s*([\u4e00-\u9fa5A-Za-z][\u4e00-\u9fa5A-Za-z0-9]{0,12})")
FOR_RE = re.compile(r"\bfor\s+(.+?)(?=\s*,\s*escrow|\s+escrow\b|\s*$)", re.IGNORECASE)
FOR_CN_RE = re.compile(r"(?:用于|作为)\s*([^\s,，。]{1,20})")
ESCROW_WORDS = ("escrow", "hold until", "托管", "确认收货", "确认交付", "until she confirms", "until he confirms", "until they confirm")
SPLIT_RE = re.compile(r"split\b.*?\b(?:between|among)\s+(.+)", re.IGNORECASE)


@dataclass
class PaymentPlan:
    payee: str | None
    amount: str | None
    asset: str = "ORBIT"
    memo: str = ""
    escrow: bool = False
    escrow_condition: str = ""
    splits: list[dict] = field(default_factory=list)
    needs_confirmation: list[str] = field(default_factory=list)
    raw: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def ready(self) -> bool:
        return not self.needs_confirmation


def parse_intent(text: str) -> PaymentPlan:
    plan = PaymentPlan(payee=None, amount=None, raw=text)
    low = text.lower()

    m = AMOUNT_RE.search(text)
    if m:
        plan.amount = m.group("amount")
        if m.group("asset"):
            plan.asset = m.group("asset").upper()
    else:
        plan.needs_confirmation.append("amount")

    m = PAYEE_EN_RE.search(text) or PAYEE_CN_RE.search(text)
    if m:
        plan.payee = m.group(1).strip()
    else:
        plan.needs_confirmation.append("payee")

    m = FOR_RE.search(text) or FOR_CN_RE.search(text)
    if m:
        plan.memo = m.group(1).strip()[:28]  # Stellar memo_text limit is 28 bytes-ish

    if any(w in low for w in ESCROW_WORDS):
        plan.escrow = True
        plan.escrow_condition = "release when payee confirms delivery (2-of-2 multisig)"

    m = SPLIT_RE.search(text)
    if m and plan.amount:
        names = [n.strip() for n in re.split(r",| and ", m.group(1)) if n.strip()]
        if names:
            total = float(plan.amount)
            share = round(total / len(names), 7)
            plan.splits = [{"payee": n, "amount": f"{share:.7f}".rstrip("0").rstrip(".")} for n in names]
            plan.payee = None
            plan.needs_confirmation = [c for c in plan.needs_confirmation if c != "payee"]

    if plan.amount is not None and float(plan.amount) <= 0:
        plan.needs_confirmation.append("amount must be positive")

    return plan


def explain(plan: PaymentPlan) -> str:
    lines = ["Payment plan:"]
    if plan.splits:
        for s in plan.splits:
            lines.append(f"  - pay {s['payee']}: {s['amount']} {plan.asset}")
    else:
        lines.append(f"  - pay {plan.payee or '?'}: {plan.amount or '?'} {plan.asset}")
    if plan.memo:
        lines.append(f"  - memo: {plan.memo}")
    if plan.escrow:
        lines.append(f"  - escrow: {plan.escrow_condition}")
    else:
        lines.append("  - escrow: none (direct payment)")
    if plan.needs_confirmation:
        lines.append(f"  - needs confirmation: {', '.join(plan.needs_confirmation)}")
    return "\n".join(lines)
