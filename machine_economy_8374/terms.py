"""Zero-spend discovery/price/recipient contract candidate.

Pure projections only: integrate into current endpoint/proxy after exact live
source custody and authorization. No payment presentation or signing.
"""
from __future__ import annotations
import copy, re
from dataclasses import dataclass

ORIGIN="https://8374.stegverse.org"
NETWORK="eip155:8453"
ASSET="0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
TIERS={"receipt-only":500,"full-evaluation":15000}
class TermsError(ValueError): pass
def addr(x):
    if not isinstance(x,str) or not re.fullmatch(r"0x[0-9a-fA-F]{40}",x): raise TermsError("invalid recipient")
    return x.lower()
def option(a):
    if a.get("scheme")!="exact" or a.get("network")!=NETWORK or addr(a.get("asset"))!=ASSET: raise TermsError("unapproved rail")
    return ("exact",NETWORK,ASSET,addr(a.get("payTo")))
def approved_options(offer):
    """Offer must be independently authenticated/approved, never built from challenge."""
    options={option(a) for a in offer["payment_requirements"]["accepts"]}
    if not options: raise TermsError("no approved options")
    return options
def assert_recipient(accepted,offer):
    """Call before any payment authorization verification or execution."""
    if option(accepted) not in approved_options(offer): raise TermsError("recipient not bound in approved offer")
def discovery_manifest():
    # Same payload for either spelling. Free catalog is separately typed.
    return {"version":1,"resources":[ORIGIN+"/crossing"],
            "discovery_links":{"router_catalog":{"url":ORIGIN+"/router/catalog","method":"GET","payment_required":False}},
            "chain_export":{"rules":"receipt-chain-rules/1","export_url":ORIGIN+"/chain/export.ndjson","manifest_url":ORIGIN+"/chain/manifest.json","verifier_url":ORIGIN+"/chain/verifier.py"}}
def discovery_for_path(path):
    if path not in ("/.well-known/x402","/.well-known/x402.json"): raise TermsError("unknown manifest path")
    return discovery_manifest()

@dataclass(frozen=True)
class FlatPriceEvidence:
    mode:str
    price_micro:int
    evidence_ref:str
    realized_cost_upper_micro:int|None=None
    margin_micro:int|None=None
    def __post_init__(self):
        if type(self.price_micro) is not int or self.price_micro<=0 or not self.evidence_ref: raise TermsError("approved price evidence required")
        if self.mode=="facilitator":
            # Only activates if independently approved facilitator-mode evidence exists.
            if self.price_micro!=1500: raise TermsError("canonical facilitator receipt-only price must be 1500")
        elif self.mode=="self-relayer":
            if type(self.realized_cost_upper_micro) is not int or self.realized_cost_upper_micro<0 or type(self.margin_micro) is not int or self.margin_micro<1 or self.price_micro<self.realized_cost_upper_micro+self.margin_micro: raise TermsError("self-relay floor not evidenced")
        else: raise TermsError("unsupported settlement mode")

def quote_metadata():
    # Local extension, not a claim that a third-party x402 directory supports it.
    return {"mode":"quote-required","currency":"USD","asset":"USDC",
            "quote_source":ORIGIN+"/crossing","governance_fee_micro_usdc":TIERS.copy(),
            "total_rule":"governance_fee_plus_current_settlement_charge","flat_all_inclusive":False}
def reconcile_openapi(document):
    out=copy.deepcopy(document)
    op=out["paths"]["/crossing"]["post"]
    op["x-payment-info"]["price"]=quote_metadata()
    op["description"]="Unsigned POST returns the authoritative all-in quote: governance fee plus current settlement charge. No fixed total price is published until approved realized-cost/settlement-mode evidence exists."
    return out
def reconcile_challenges(v1,v2,approved_offer,*,tier,observed_at_unix):
    """Retain only externally approved options; require v1/v2 identical totals.
    Ingress must also use assert_recipient; projection alone is not a payment gate.
    """
    if v1.get("x402Version")!=1 or v2.get("x402Version")!=2: raise TermsError("invalid challenge versions")
    a,b=copy.deepcopy(v1),copy.deepcopy(v2); allow=approved_options(approved_offer)
    if tier not in TIERS or type(observed_at_unix) is not int: raise TermsError("known tier and observation time required")
    price=a.get("pricing")
    if not isinstance(price,dict) or not isinstance(b.get("pricing"),dict): raise TermsError("missing pricing")
    quote=price.get("settlement_charge",{})
    fee=price.get("governance_fee_micro_usdc")
    charge=quote.get("settlement_charge_micro_usdc")
    total=price.get("total_micro_usdc")
    if type(fee) is not int or fee!=TIERS[tier] or type(charge) is not int or charge<0 or type(total) is not int or total!=fee+charge: raise TermsError("invalid total")
    p2=b["pricing"]
    if (p2.get("governance_fee_micro_usdc"),p2.get("settlement_charge_micro_usdc"),p2.get("total_micro_usdc"),p2.get("settlement_charge_quote"))!=(fee,charge,total,quote): raise TermsError("v1/v2 pricing disagreement")
    at,ttl=quote.get("quoted_at_unix"),quote.get("quote_ttl_seconds")
    if quote.get("quote_stale") is not False or type(at) is not int or type(ttl) is not int or ttl<=0 or not at<=observed_at_unix<at+ttl: raise TermsError("quote not valid at observation")
    def normalized(e,key):
        kept=[]; pairs=set()
        for row in e["accepts"]:
            k=option(row)
            if k not in allow: continue
            val=row[key]
            if not isinstance(val,str) or not re.fullmatch(r"[1-9][0-9]*",val): raise TermsError("invalid quote amount")
            if int(val)!=total: raise TermsError("challenge amount differs from total")
            if key=="maxAmountRequired":
                if row.get("tier")!=tier or row.get("governance_fee_micro_usdc")!=fee or row.get("settlement_charge_micro_usdc")!=charge or row.get("total_micro_usdc")!=total or row.get("settlement_charge_quote")!=quote: raise TermsError("v1 option pricing disagreement")
                row["governance_fee_usd"]=fee/1000000
                row["amount_usd"]=total/1000000
            if type(row.get("maxTimeoutSeconds")) is not int or row["maxTimeoutSeconds"]<=0:raise TermsError("invalid quote timeout")
            term=(k,int(val),row["maxTimeoutSeconds"])
            if term in pairs:raise TermsError("duplicate payment option")
            pairs.add(term);kept.append(row)
        if {option(row) for row in kept}!=allow: raise TermsError("approved options incomplete")
        e["accepts"]=kept
        return pairs
    if normalized(a,"maxAmountRequired")!=normalized(b,"amount"): raise TermsError("v1/v2 option disagreement")
    return a,b
def receipt_only_flat_price(policy,*,verified_active_mode,independently_verified_ref):
    """Design candidate, not active production pricing. Refuse unverified mode.
    Full-evaluation tier requires its own approved cost/price determination.
    """
    if not isinstance(policy,FlatPriceEvidence) or policy.mode!=verified_active_mode or policy.evidence_ref!=independently_verified_ref: raise TermsError("flat price activation evidence missing")
    return policy.price_micro
