# Stellar Hacks: Full Orbit — submission pack

- Hackathon: https://dorahacks.io/hackathon/stellar-hacks-full-orbit/detail
- Deadline: 2026-12-29 20:00 UTC
- Project name: OrbitPay
- One-liner: An AI payment copilot on Stellar — type what you mean, it builds the plan, escrows with 2-of-2 multisig, and shows you exactly what the public ledger reveals.
- Repo: https://github.com/steady-auditor-93/orbitpay (to be created by browser task; upload this folder except .venv and video/)
- Demo video: orbitpay-demo.mp4 (43s) — upload to GitHub Release v1.0, paste link
- Testnet evidence: evidence.json; key txs:
  - Escrow 2-of-2 config: 3b29830e8a3f2ffedd3ec1f7eb9db38251a0e2d2916bee74e0e50c0bf20e6b54
  - Escrow deposit: 9d95d9585949a460f9c7bc145fb19ca042b1b9e3dbbff2967ab5f18c3dcaf1a2
  - Release: 77f59a4b15a2b76bb09b2e892558bd22b09cdaf583409083086147024312570d
  - Splits: d409981f0b07017705ebc166571616ba296edd58d9953d024a9c18a806ba6a27, 0235d963ce3ca32ecdf321d41a3c048e0f10ae996b0d3d436275e2715defdb00
- Run instructions: see README (one command: .venv/bin/python demo.py)

## BUIDL description (paste into DoraHacks)

OrbitPay is an AI payment copilot for Stellar. You type a sentence —
"pay Alice 25 ORBIT for the logo design, escrow until she confirms
delivery" — and OrbitPay parses it into an auditable payment plan
(deterministic EN/CN parser; ungrounded fields are flagged, never
guessed), opens a 2-of-2 multisig escrow on Stellar where neither side
can move funds alone, releases on delivery confirmation, and produces a
verifiable receipt plus an "observer view" showing exactly what the
public ledger exposes.

Everything runs on Stellar testnet with real transactions: asset
issuance, trustlines, multisig escrow setup (master weight 0, threshold
2), escrow deposit and dual-signature release, and split payments. All
hashes are in evidence.json and linked in the README. Alice's balance
goes 0 → 25 ORBIT on release.

Judging fit: working product (end-to-end testnet flow, one-command
demo, 6 unit tests), innovation (intent-to-escrow copilot with honest
privacy exposure), market fit (freelancers, small teams, and AI agents
paying for delivered work), code quality (small auditable modules, no
committed secrets).

Honest limits: amounts are public on Stellar (the observer view says
so); delivery confirmation is off-chain in this prototype with the
multisig release as the enforcement point; testnet only, mainnet is a
config change.

## Browser steps for parent
1. GitHub: create repo steady-auditor-93/orbitpay (public), upload files: README.md, demo.py, evidence.json, orbitpay/__init__.py, orbitpay/agent.py, orbitpay/stellar_client.py, tests/test_agent.py, site/index.html, SUBMISSION.md. Enable Pages (main, root) — demo at https://steady-auditor-93.github.io/orbitpay/site/
2. Create Release v1.0, attach orbitpay-demo.mp4.
3. DoraHacks: sign in with GitHub (steady-auditor-93), open Stellar Hacks Full Orbit, submit BUIDL with name OrbitPay, repo link, video link, description above.
