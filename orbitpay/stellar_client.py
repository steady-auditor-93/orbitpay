"""Stellar testnet client: accounts, asset issuance, payments, 2-of-2
multisig escrow, and verifiable receipts.

Everything here runs against the public Stellar testnet (Horizon +
friendbot). No real funds are involved; the same code paths work on
mainnet by switching the network passphrase and Horizon URL.
"""

from __future__ import annotations

import json
import urllib.request

from stellar_sdk import (
    Asset,
    Keypair,
    Network,
    Server,
    Signer,
    TransactionBuilder,
)

HORIZON = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org/?addr={addr}"
EXPLORER_TX = "https://stellar.expert/explorer/testnet/tx/{hash}"
EXPLORER_ACCOUNT = "https://stellar.expert/explorer/testnet/account/{addr}"


class OrbitClient:
    def __init__(self) -> None:
        self.server = Server(HORIZON)
        self.passphrase = Network.TESTNET_NETWORK_PASSPHRASE

    # -- accounts ------------------------------------------------------
    def create_funded_account(self) -> Keypair:
        kp = Keypair.random()
        req = urllib.request.Request(
            FRIENDBOT.format(addr=kp.public_key),
            headers={"User-Agent": "Mozilla/5.0 (OrbitPay demo)"},
        )
        body = None
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    body = json.loads(r.read().decode())
                break
            except Exception:
                if attempt == 4:
                    raise
                import time
                time.sleep(3 * (attempt + 1))
        if not body.get("successful"):
            raise RuntimeError(f"friendbot failed: {body}")
        return kp

    def create_account_from(self, funder: Keypair, starting_balance: str = "100") -> Keypair:
        """Create a new account funded by an existing one (no friendbot)."""
        kp = Keypair.random()
        self._submit(
            funder,
            lambda tb: tb.append_create_account_op(
                destination=kp.public_key, starting_balance=starting_balance
            ),
        )
        return kp

    def load(self, public_key: str):
        return self.server.load_account(public_key)

    def balances(self, public_key: str) -> dict:
        raw = self.server.accounts().account_id(public_key).call()
        out = {}
        for b in raw.get("balances", []):
            code = b.get("asset_code") or "XLM"
            out[code] = b["balance"]
        return out

    # -- tx plumbing ---------------------------------------------------
    def _submit(self, source_kp: Keypair, ops_builder, memo: str = "") -> dict:
        acct = self.load(source_kp.public_key)
        tb = TransactionBuilder(
            source_account=acct,
            network_passphrase=self.passphrase,
            base_fee=100,
        )
        ops_builder(tb)
        if memo:
            tb.add_text_memo(memo[:28])
        tx = tb.set_timeout(180).build()
        tx.sign(source_kp)
        resp = self.server.submit_transaction(tx)
        return {"hash": resp["hash"], "ledger": resp["ledger"], "url": EXPLORER_TX.format(hash=resp["hash"])}

    def trust_asset(self, kp: Keypair, asset: Asset) -> dict:
        return self._submit(kp, lambda tb: tb.append_change_trust_op(asset=asset))

    def pay(self, src: Keypair, dst_public: str, asset: Asset, amount: str, memo: str = "") -> dict:
        return self._submit(
            src,
            lambda tb: tb.append_payment_op(destination=dst_public, asset=asset, amount=amount),
            memo=memo,
        )

    # -- 2-of-2 multisig escrow ---------------------------------------
    def open_escrow(self, funder: Keypair, payee_public: str, asset: Asset, amount: str) -> dict:
        """Create an escrow account controlled 2-of-2 by funder+payee.

        The escrow account is funded with XLM reserves by the funder, its
        master key weight is set to 0, and both parties are added as
        signers with threshold 2 — so neither side can move the escrowed
        funds alone. Release requires both signatures.
        """
        escrow_kp = Keypair.random()
        # 1) create + fund escrow account (reserves for account + trustline + 2 signers)
        create = self._submit(
            funder,
            lambda tb: tb.append_create_account_op(destination=escrow_kp.public_key, starting_balance="5"),
        )
        # 2) escrow trusts the asset
        trust = self.trust_asset(escrow_kp, asset)
        # 3) set 2-of-2: add payee + funder as signers, master weight 0, thresholds 2
        def configure(tb):
            tb.append_set_options_op(
                signer=Signer.ed25519_public_key(payee_public, 1),
            )
            tb.append_set_options_op(
                signer=Signer.ed25519_public_key(funder.public_key, 1),
            )
            tb.append_set_options_op(
                master_weight=0, low_threshold=2, med_threshold=2, high_threshold=2,
            )
        config = self._submit(escrow_kp, configure)
        # 4) funder deposits the escrowed amount
        deposit = self.pay(funder, escrow_kp.public_key, asset, amount, memo="orbitpay escrow")
        return {
            "escrow_account": escrow_kp.public_key,
            "escrow_secret_note": "master key weight is 0; secret is useless after setup and is discarded",
            "create_tx": create,
            "trust_tx": trust,
            "config_tx": config,
            "deposit_tx": deposit,
        }

    def release_escrow(self, escrow_public: str, funder: Keypair, payee: Keypair, asset: Asset, amount: str) -> dict:
        """Release escrowed funds to the payee; requires both signatures."""
        acct = self.load(escrow_public)
        tb = TransactionBuilder(
            source_account=acct,
            network_passphrase=self.passphrase,
            base_fee=100,
        )
        tb.append_payment_op(destination=payee.public_key, asset=asset, amount=amount)
        tb.add_text_memo("orbitpay release")
        tx = tb.set_timeout(180).build()
        tx.sign(funder)
        tx.sign(payee)
        resp = self.server.submit_transaction(tx)
        return {"hash": resp["hash"], "ledger": resp["ledger"], "url": EXPLORER_TX.format(hash=resp["hash"])}

    # -- observer view --------------------------------------------------
    def observer_view(self, tx_hash: str) -> dict:
        """What a passive observer of the public ledger can see for a tx."""
        tx = self.server.transactions().transaction(tx_hash).call()
        ops = self.server.operations().for_transaction(tx_hash).call()
        visible = []
        for op in ops["_embedded"]["records"]:
            item = {"type": op["type"], "source": op["source_account"]}
            for k in ("amount", "asset_code", "from", "to", "starting_balance", "destination"):
                if k in op:
                    item[k] = op[k]
            visible.append(item)
        return {
            "tx_hash": tx_hash,
            "ledger": tx["ledger"],
            "memo": tx.get("memo", ""),
            "operations_visible_to_everyone": visible,
            "not_on_ledger": [
                "the natural-language intent text",
                "the off-chain delivery confirmation",
                "any identity beyond public keys",
            ],
        }
