# OrbitPay — an AI payment copilot on Stellar

**Type what you mean. OrbitPay builds the plan, moves the money, and shows
you exactly what the public ledger reveals.**

> "pay Alice 25 ORBIT for the logo design, escrow until she confirms delivery"

OrbitPay parses that sentence into an auditable payment plan, opens a
**2-of-2 multisig escrow** on Stellar (neither side can move the funds
alone), releases it when delivery is confirmed, and produces a verifiable
receipt plus an *observer view* of what everyone else can see.

Built for **Stellar Hacks: Full Orbit** (Dec 2026). Everything below runs
on the Stellar **testnet** with real transactions — hashes are in
[`evidence.json`](evidence.json) and linked throughout this README.

## What it does

1. **Intent parsing (EN + 中文)** — deterministic, rule-based extraction of
   payee, amount, asset, memo, escrow condition, and equal splits. Fields
   it cannot ground in your words are flagged for confirmation, never
   guessed. (`orbitpay/agent.py`, 6 unit tests)
2. **Escrow without a middleman** — a Stellar account whose master key
   weight is set to 0, with funder + payee as the only signers at
   threshold 2. Release needs both signatures. (`orbitpay/stellar_client.py`)
3. **Split payments** — "split 30 ORBIT between Bob and Carol" becomes two
   on-chain payments in one plan.
4. **Observer view** — for any transaction, OrbitPay lists exactly what a
   passive ledger observer sees (amounts, accounts, memo) and what never
   touches the ledger (your intent text, the delivery confirmation, your
   identity). Honest privacy: amounts are public on Stellar; OrbitPay
   doesn't pretend otherwise — it shows you the exposure before you send.

## Verified on testnet

From the recorded demo run (`evidence.json`):

| Step | Transaction |
| --- | --- |
| Mint 1,000 ORBIT to funder | [`ba6eafd1…`](https://stellar.expert/explorer/testnet/tx/ba6eafd18dc8353f3e29640a3417a6c4c8c94af40221b2396aedf448c414c1d6) |
| Escrow account created | [`361a6e5d…`](https://stellar.expert/explorer/testnet/tx/361a6e5d6687d9e4ba3277b04eb6e9f0eac172e77a3edd31f499228115f78a7f) |
| Escrow set to 2-of-2 multisig | [`3b29830e…`](https://stellar.expert/explorer/testnet/tx/3b29830e8a3f2ffedd3ec1f7eb9db38251a0e2d2916bee74e0e50c0bf20e6b54) |
| 25 ORBIT escrow deposit | [`9d95d958…`](https://stellar.expert/explorer/testnet/tx/9d95d9585949a460f9c7bc145fb19ca042b1b9e3dbbff2967ab5f18c3dcaf1a2) |
| Escrow release (both signatures) | [`77f59a4b…`](https://stellar.expert/explorer/testnet/tx/77f59a4b15a2b76bb09b2e892558bd22b09cdaf583409083086147024312570d) |
| Split payment → Bob | [`d409981f…`](https://stellar.expert/explorer/testnet/tx/d409981f0b07017705ebc166571616ba296edd58d9953d024a9c18a806ba6a27) |
| Split payment → Carol | [`0235d963…`](https://stellar.expert/explorer/testnet/tx/0235d963ce3ca32ecdf321d41a3c048e0f10ae996b0d3d436275e2715defdb00) |

Alice's ORBIT balance: `0` before release → `25.0000000` after. The demo
re-runs end-to-end and regenerates `evidence.json` with fresh hashes.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install stellar-sdk pytest
.venv/bin/python -m pytest tests/ -q     # 6 passed
.venv/bin/python demo.py                 # full testnet flow, writes evidence.json
```

One command demo: `.venv/bin/python demo.py`. It creates five testnet
accounts (one friendbot call; the rest are created on-chain), issues the
ORBIT demo asset, runs the escrow flow and the split flow, and prints the
observer view. No secrets are committed; testnet keys are generated fresh
per run and discarded.

## Who it's for

Freelancers, small teams, and AI agents that need to pay for work with a
delivery condition — without trusting a platform to hold the money, and
without learning Stellar's signer model first. The plan is shown before
anything is signed; the receipt is verifiable by anyone.

## Honest limitations

- Amounts and counterparties are public on Stellar. OrbitPay's observer
  view makes that explicit; confidential amounts would need a ZK layer
  (Stellar's 2026 ZK upgrades are the natural next step).
- Delivery confirmation is an off-chain signal in this prototype; the
  multisig release is the enforcement point. A production version would
  bind confirmation to a signed attestation or an oracle.
- Testnet only in this submission; mainnet is a config change
  (passphrase + Horizon URL), plus real asset issuers (e.g. USDC).

## Layout

```
orbitpay/agent.py           intent parser (EN/CN) + plan explanation
orbitpay/stellar_client.py  testnet client: accounts, payments, 2-of-2 escrow, observer view
demo.py                     end-to-end demo (writes evidence.json)
tests/test_agent.py         parser unit tests
site/index.html             static demo page with live tx links
evidence.json               recorded testnet run
```

MIT licensed. Built during the Full Orbit submission window.
