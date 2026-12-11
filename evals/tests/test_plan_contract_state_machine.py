"""Stateful lineage tests for the effective-contract validator.

A chain of plan, amendment and epoch-closure records is built through the real
`validate_effective_contract`. The valid chain must be accepted, and every
corruption below must be rejected with its specific message so it cannot pass
by tripping an unrelated earlier check.
"""
import copy
import hashlib
import json

from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, precondition, rule

from evals.validators.plan_contract import validate_effective_contract


STALE_BASE = "stale live base/candidate"
UNBOUND = "missing or stale preceding integration result"
NO_EVIDENCE = "missing preceding candidate evidence"
NO_CLOSURE = "missing authenticated epoch closure"
WRONG_CLOSURE = "previous amendment epoch not closed"
UNEXPECTED_CLOSURE = "unexpected epoch closure"
FORKED = "amendment sequence/predecessor mismatch"
REORDERED = "base continuity mismatch"
PLAN_DIGEST = "full-plan digest mismatch"
AMENDMENT_DIGEST = "amendment digest mismatch"
EFFECTIVE_DIGEST = "effective tip/digest mismatch"

SHAS = st.integers(min_value=0, max_value=16**40 - 1).map(lambda n: f"{n:040x}")
PR = "https://example.test/pull/2"
SOURCE = {"url": "https://example.test/issues/1", "digest": "1" * 64}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def other(value):
    return ("0" if value[0] != "0" else "1") + value[1:]


class Chain:
    """Model of the current epoch plus the closed tip of the previous one."""

    def __init__(self, initial_base="a" * 40, head="b" * 40):
        self.epoch = 1
        self.prev_tip = None
        self.closed_tips = []
        self.initial_base = initial_base
        self.head0 = head
        self.steps = []  # (new_base, candidate) per amendment
        self.results = []  # accepted receipt candidate per amendment

    @property
    def last_base(self):
        return self.steps[-1][0] if self.steps else self.initial_base

    @property
    def accepted_head(self):
        return self.results[-1] if self.results else self.head0

    @property
    def last_head(self):
        return self.steps[-1][1] if self.steps else self.head0

    def add(self, new_base, result):
        """Append an amendment starting from the accepted head; `result` is its receipt candidate."""
        if new_base == self.last_base:
            new_base = other(new_base)
        receipt = tip = None
        if self.steps:
            packet, trusted, _ = self.build()
            tip, receipt = packet["effective"], trusted["result"]
        self.steps.append((new_base, self.accepted_head))
        self.results.append(result)
        if tip is not None and receipt is not None:
            # The earlier accepted receipt is exactly what the next state uses as its prior result.
            assert self.build()[1]["prior_results"][tip["url"]] == receipt

    def close(self):
        tips = self.build()[2]
        self.prev_tip, self.closed_tips = tips[-1], tips
        self.initial_base, self.head0 = self.last_base, self.accepted_head
        self.steps, self.results, self.epoch = [], [], self.epoch + 1

    def build(self, ready=None, closure="auto", previous=None, sequences=None):
        """Return (packet, trusted, tips). `closure` is auto|omit|identity; `previous` maps index to identity."""
        ready = bool(self.steps) if ready is None else ready
        body = f"Plan revision {self.epoch}."
        if closure == "auto" and self.prev_tip is not None:
            closure = self.prev_tip
        if isinstance(closure, dict):
            body += "\n**Epoch closure:** " + canonical({
                "effective": closure, "retained_work": ["receipt work"], "evidence": ["rerun suite"]})
        plan = {"url": f"https://example.test/issues/1#plan-{self.epoch}", "author": "runner",
                "body": body, "revision": self.epoch, "digest": digest(body)}
        tip = {"url": plan["url"], "digest": plan["digest"]}
        tips, amendments = [tip], []
        trusted = {
            "author": "runner", "plan": {"url": plan["url"], "digest": plan["digest"], "revision": self.epoch},
            "source": SOURCE, "initial_base": self.initial_base, "owner": "runner", "worktree": "/task",
            "branch": "cb/task", "pr": PR, "previous_epoch": self.prev_tip, "result": None,
            "readback_complete": True, "bodies": {plan["url"]: digest(body)}, "prior_results": {},
        }
        old_base, old_head = self.initial_base, None
        for index, (new_base, candidate) in enumerate(self.steps, 1):
            payload = {
                "source": SOURCE, "plan": {"url": plan["url"], "digest": plan["digest"]},
                "sequence": (sequences or {}).get(index, index), "previous": (previous or {}).get(index, tip),
                "old_base": old_base, "new_base": new_base, "candidate": candidate,
                "expected_head": candidate, "result_candidate": None, "owner": "runner",
                "worktree": "/task", "branch": "cb/task", "pr": PR, "classification": "unchanged-scope",
                "rationale": "Same approved scope.", "overlap": ["validator"], "integration": ["use validator"],
                "retained_work": ["receipt work"], "invalidated_evidence": ["old tests"],
                "required_evidence": ["tests at resulting head"],
            }
            text = "<!-- to-plan:integration-amendment:v1 -->\n```json\n" + canonical(payload) + "\n```\n"
            record = {"url": f"https://example.test/issues/1#amendment-{self.epoch}-{index}",
                      "author": "runner", "body": text, "digest": digest(canonical(payload))}
            if index > 1:
                trusted["prior_results"][tip["url"]] = {
                    "effective": tip, "base": old_base, "candidate": candidate, "starting_candidate": old_head,
                    "pr": PR, "owner": "runner", "checks": ["tests"], "review_coverage": ["review"]}
            trusted["bodies"][record["url"]] = digest(text)
            amendments.append(record)
            tip = {"url": record["url"], "digest": digest(canonical({"previous": tip["digest"], "amendment": record["digest"]}))}
            tips.append(tip)
            old_base, old_head = new_base, candidate
        trusted["base"], trusted["head"] = self.last_base, self.last_head
        packet = {"plan": plan, "amendments": amendments, "effective": tip, "result": None}
        if ready:
            result = {"candidate": self.results[-1], "base": self.last_base, "starting_candidate": self.last_head,
                      "effective": tip, "pr": PR, "owner": "runner", "checks": ["tests"], "review_coverage": ["review"]}
            packet["ready"], packet["result"] = True, result
            trusted["result"], trusted["head"] = copy.deepcopy(result), self.results[-1]
        return packet, trusted, tips


def corruptions(chain):
    """Yield (name, packet, trusted, expected_failure) for every corruption that applies."""
    n = len(chain.steps)
    packet, trusted, tips = chain.build()

    def variant(**kwargs):
        return chain.build(**kwargs)[:2]

    # With no amendments or result the validator takes the head from trusted itself, so only base can be stale.
    for key in ("base", "head") if n else ("base",):
        p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
        t[key] = other(t[key])
        yield f"stale-{key}", p, t, STALE_BASE
    for k in range(2, n + 1):
        key = tips[k - 1]["url"]
        p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
        del t["prior_results"][key]
        yield f"unbound-missing-{k}", p, t, UNBOUND
        for field in ("effective", "base", "candidate", "starting_candidate", "pr", "owner"):
            p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
            del t["prior_results"][key][field]
            yield f"unbound-drop-{field}-{k}", p, t, UNBOUND
            p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
            t["prior_results"][key][field] = "unrelated"
            yield f"unbound-alter-{field}-{k}", p, t, UNBOUND
        p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
        t["prior_results"][key]["checks"] = []
        yield f"unbound-no-checks-{k}", p, t, NO_EVIDENCE
    if chain.prev_tip is None:
        p, t = variant(closure=tips[0])
        yield "closure-unexpected", p, t, UNEXPECTED_CLOSURE
    else:
        p, t = variant(closure="omit")
        yield "closure-missing", p, t, NO_CLOSURE
        p, t = variant(closure=dict(chain.prev_tip, digest=other(chain.prev_tip["digest"])))
        yield "closure-wrong-digest", p, t, WRONG_CLOSURE
        if len(chain.closed_tips) > 1:
            p, t = variant(closure=chain.closed_tips[-2])
            yield "closure-older-tip", p, t, WRONG_CLOSURE
    for k in range(2, n + 1):
        for name, bad in {"plan": tips[0], "older": tips[max(k - 2, 0)], "zero": dict(tips[k - 1], digest="0" * 64)}.items():
            if bad != tips[k - 1]:
                p, t = variant(previous={k: bad})
                yield f"fork-{name}-{k}", p, t, FORKED
    for k in range(1, n):
        p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
        p["amendments"][k - 1], p["amendments"][k] = p["amendments"][k], p["amendments"][k - 1]
        yield f"reorder-{k}", p, t, REORDERED
        # Only the declared order is wrong: bases, digests and prior-result bindings stay intact.
        p, t = variant(sequences={k: k + 1, k + 1: k})
        yield f"sequence-swap-{k}", p, t, FORKED
    for k in range(1, n + 1):
        p, t = variant(sequences={k: k + 1})
        yield f"sequence-gap-{k}", p, t, FORKED
    p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
    p["plan"]["digest"] = t["plan"]["digest"] = other(p["plan"]["digest"])
    yield "digest-plan", p, t, PLAN_DIGEST
    for k in range(1, n + 1):
        p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
        p["amendments"][k - 1]["digest"] = other(p["amendments"][k - 1]["digest"])
        yield f"digest-amendment-{k}", p, t, AMENDMENT_DIGEST
    p, t = copy.deepcopy(packet), copy.deepcopy(trusted)
    p["effective"] = dict(p["effective"], digest=other(p["effective"]["digest"]))
    yield "digest-effective", p, t, EFFECTIVE_DIGEST


def check(chain):
    names = set()
    for ready in {False, bool(chain.steps)}:
        assert validate_effective_contract(*chain.build(ready=ready)[:2]) == [], (ready, chain.steps)
    for name, packet, trusted, expected in corruptions(chain):
        assert validate_effective_contract(packet, trusted) == [expected], name
        names.add(name.rsplit("-", 1)[0] if name[-1].isdigit() else name)
    return names


class LineageMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.chain = Chain()

    @rule(new_base=SHAS, result=SHAS)
    @precondition(lambda self: len(self.chain.steps) < 4)
    def amend(self, new_base, result):
        self.chain.add(new_base, result)

    @rule()
    def close_epoch(self):
        self.chain.close()

    @invariant()
    def lineage_is_enforced(self):
        check(self.chain)


TestLineage = LineageMachine.TestCase


def pinned(epochs, amendments):
    chain = Chain()
    for epoch in range(epochs):
        for i in range(amendments):
            chain.add(f"{epoch}{i}1".ljust(40, "d"), f"{epoch}{i}2".ljust(40, "e"))
        if epoch < epochs - 1:
            chain.close()
    return chain


def test_valid_chain_is_accepted_and_every_corruption_rejected_in_two_epochs():
    names = check(pinned(2, 3))
    assert names >= {
        "stale-base", "stale-head", "unbound-missing", "unbound-drop-effective", "unbound-alter-owner",
        "unbound-no-checks", "closure-missing", "closure-wrong-digest", "closure-older-tip", "fork-plan",
        "fork-older", "fork-zero", "reorder", "sequence-swap", "sequence-gap", "digest-plan", "digest-amendment", "digest-effective",
    }


def test_first_epoch_and_empty_chains_reject_what_applies():
    assert check(pinned(1, 1)) >= {"stale-base", "closure-unexpected", "digest-effective"}
    assert "closure-unexpected" in check(pinned(1, 3))
    empty = Chain()
    assert validate_effective_contract(*empty.build()[:2]) == []
    check(empty)
    empty.close()
    assert "closure-missing" in check(empty)


def test_ready_without_result_is_not_accepted():
    packet, trusted, _ = pinned(1, 2).build(ready=False)
    packet["ready"] = True
    assert validate_effective_contract(packet, trusted) == ["pending integration result cannot claim ready"]


def test_accepted_receipt_carries_into_next_amendment_and_epoch():
    chain = pinned(1, 2)
    first = Chain()
    first.add("1" * 40, "2" * 40)
    packet, trusted, _ = first.build()
    receipt = trusted["result"]
    assert validate_effective_contract(packet, trusted) == []
    first.add("3" * 40, "4" * 40)
    assert first.steps[1][1] == receipt["candidate"]
    assert first.build()[1]["prior_results"][packet["effective"]["url"]] == receipt
    assert chain.steps[1][1] == chain.results[0]
    accepted = chain.results[-1]
    chain.close()
    assert chain.head0 == accepted == chain.build(ready=False)[1]["head"]
    chain.add("5" * 40, "6" * 40)
    assert chain.steps[0][1] == accepted
    check(chain)
