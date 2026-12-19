#!/usr/bin/env python3
"""OrbitPay end-to-end demo on Stellar testnet.

Run:  .venv/bin/python demo.py
Writes evidence.json with every transaction hash + explorer link.
"""

import json
import sys

from stellar_sdk import Asset

from orbitpay.agent import parse_intent, explain
from orbitpay.stellar_client import OrbitClient, EXPLORER_ACCOUNT

client = OrbitClient()
evidence = {"network": "stellar-testnet", "steps": []}


def log(step: str, data: dict) -> None:
    print(f"\n== {step} ==")
    print(json.dumps(data, indent=2)[:1200])
    evidence["steps"].append({"step": step, "data": data})


def main() -> int:
    print("Creating testnet accounts (1 friendbot call, rest on-chain)...")
    issuer = client.create_funded_account()
    funder = client.create_account_from(issuer)
    alice = client.create_account_from(issuer)
    bob = client.create_account_from(issuer)
    carol = client.create_account_from(issuer)
    log("accounts", {
        "issuer": issuer.public_key, "funder": funder.public_key,
        "alice": alice.public_key, "bob": bob.public_key, "carol": carol.public_key,
        "explorer": EXPLORER_ACCOUNT.format(addr=funder.public_key),
    })

    orbit = Asset("ORBIT", issuer.public_key)
    for kp in (funder, alice, bob, carol):
        client.trust_asset(kp, orbit)
    mint = client.pay(issuer, funder.public_key, orbit, "1000", memo="orbitpay demo mint")
    log("mint 1000 ORBIT to funder", mint)

    intent = "pay Alice 25 ORBIT for the logo design, escrow until she confirms delivery"
    plan = parse_intent(intent)
    print("\nIntent:", intent)
    print(explain(plan))
    assert plan.ready and plan.escrow and plan.amount == "25"
    log("parsed plan", plan.to_dict())

    escrow = client.open_escrow(funder, alice.public_key, orbit, plan.amount)
    log("escrow opened (2-of-2 multisig)", escrow)
    print("Alice balance before release:", client.balances(alice.public_key))

    print("\nAlice confirms delivery off-chain -> releasing escrow (needs both signatures)...")
    release = client.release_escrow(escrow["escrow_account"], funder, alice, orbit, plan.amount)
    log("escrow released", release)
    print("Alice balance after release:", client.balances(alice.public_key))

    intent2 = "split 30 ORBIT between Bob and Carol"
    plan2 = parse_intent(intent2)
    print("\nIntent:", intent2)
    print(explain(plan2))
    book = {"Bob": bob.public_key, "Carol": carol.public_key}
    split_txs = []
    for s in plan2.splits:
        split_txs.append(client.pay(funder, book[s["payee"]], orbit, s["amount"], memo="orbitpay split"))
    log("split payments", {"txs": split_txs})

    view = client.observer_view(release["hash"])
    log("observer view of release tx", view)

    with open("evidence.json", "w") as f:
        json.dump(evidence, f, indent=2)
    print("\nDone. evidence.json written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
