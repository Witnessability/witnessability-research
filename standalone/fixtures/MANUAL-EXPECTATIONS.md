# Tiny controls fixed before semantic implementation runs

Prepared 2026-10-26. These are hand-derived expectations, not measured outputs,
not a new preregistered experiment, and not an independent oracle.

All controls use identity binding and explicit finite support. Policy
`declared-model` version `1` only acknowledges the declared assumptions. It
makes no assertion about actual capture or signatures. No tests have been
run to produce the expectations below.

## mixed (one coordinate x; no faults)

Alphabet x = {0,1,2,3}. Histories f and g are false; t is true.
Honest joint supports: f={0}, g={0,2}, t={0,1}. Only empty fault allowed.
Thus exposure equals the stated honest support.

| Record | Compatible histories | Expected record verdict | Reason |
|---|---|---|---|
| 0 | f,g,t | UNRESOLVED | Both truth values remain |
| 1 | t | TRUE | Nonempty and only true |
| 2 | g | FALSE | Nonempty and only false |
| 3 | none | OUTSIDE_MODEL | Empty compatible set |
| outside | none | OUTSIDE_MODEL | Atom is outside every support/alphabet |

Raw capability is false: record 0 belongs to f and t with opposite truth.
Record 1 is nevertheless TRUE, so global failure does not force every record
verdict to be unresolved. A certificate at 0 using f/t is valid. A distinct
certificate at 0 using g/t is equally valid, though f precedes g in the input.
Changing the first witness to t makes that certificate invalid and establishes
no record verdict. The unchanged input still has the valid f/t certificate.

## separated (one coordinate x; no faults)

Alphabet x = {0,1,2}. False history f has honest support {0}; true t has {1}.
The two exposures are disjoint. Raw capability is true. Record 2 remains
OUTSIDE_MODEL; global capability does not make all syntactic records inhabited.

## alternative-faults (two coordinates a,b)

Both alphabets = {0,1}. False f has only honest 00 and true t only honest 11.
Allowed faults are {}, {a}, {b}; the family is downward closed. Record 10
comes from f by fault {a} and from t by fault {b}; it is UNRESOLVED and raw
capability is false. Each supplied honest observation is in its joint support.

## Group-binding controls (semantics finite-joint-group-1)

Prepared 2026-11-26, before any of these fixture files was evaluated. A swap
model with the structure of `group-swap` and different labels was evaluated
once during development before this section was written. The labels of
`group-swap` and `group-trivial` were renamed after their first evaluation;
their structure and the expectations below are unchanged. Expectations follow
the saturation rule in `CONTRACT.md`: each declared support is replaced by the
union of its records' orbits under the declared generators, and the identity
criteria then apply unchanged. The anchor models are the example of
`papers/claim-adjudication-v0.7/supplement/ANCHOR-EXAMPLE.md`.

### group-swap and group-trivial (one coordinate `entry`; no faults)

Alphabet {none, A, B}. The claim holds unless an entry belongs to transaction
A: true `no-entry` has honest support {none}, false `to-A` has {A} and true
`to-B` has {B}. In `group-swap` one generator exchanges A and B, as in the
preprint's example of an observation that does not check which transaction an
entry belongs to. The saturated supports are no-entry={none}, to-A={A, B} and
to-B={B, A}. `group-trivial` declares the same model with no generators, so
its supports are unchanged.

| Record | group-swap | group-trivial |
|---|---|---|
| A | UNRESOLVED (to-A, to-B) | FALSE (to-A) |
| B | UNRESOLVED (to-A, to-B) | TRUE (to-B) |
| none | TRUE (no-entry) | TRUE (no-entry) |

Raw capability is false for `group-swap` and true for `group-trivial`. The
first `group-swap` collision is to-A against to-B at record A, both honest
records A, both faults empty, because to-B's saturated support lists its
declared B before A.

### group-anchor-diagonal (coordinates d1, d2, anchor; alphabets {0,1}; no faults)

False h0 has honest 000 and true h1 has honest 110. One generator flips all
three coordinates at once. Saturated supports: h0={000, 111}, h1={110, 001}.
The two orbits are disjoint, so raw capability is true. Record 111 is FALSE
(h0), 001 is TRUE (h1) and 100 is OUTSIDE_MODEL: its orbit {100, 011} meets
neither support.

### group-anchor-diagonal-one-fault

The same model with faults {}, {d1}, {d2}, {anchor}. Record 100 comes from 000
by fault {d1} and from 110 by fault {d2}: UNRESOLVED (h0, h1). Its orbit-mate
011 comes from 111 by {d1} and from 001 by {d2}: also UNRESOLVED. Raw
capability is false; the first collision is 000 with {d1} against 110 with
{d2} at 100. A certificate at 011 with witnesses (h0, 111, {d1}) and
(h1, 001, {d2}) is valid although neither honest record is declared: both are
in the saturated supports. With h0's honest record 000 instead, the witness is
invalid, because 000 and 011 differ in {d2, anchor}.

### group-anchor-product

Three generators flip one coordinate each. Each support saturates to all
eight records. With only the empty fault, record 000 is UNRESOLVED (h0, h1)
and raw capability is false; the first collision is at 000 with honest records
000 and 000.

## Processing expectations (not mathematical verdicts)

- A mismatched externally supplied model, claim, record, policy or context pin
  rejects processing, including a fully self-consistent substituted model,
  record and certificate with the original external expected context.
- `acknowledged_assumptions=false` is admission rejection, distinct from an
  unknown policy/version and distinct from malformed input.
- Unknown schema/semantics and admitted-only capability are unsupported.
- Malformed types, duplicated JSON keys/elements and non-downward-closed fault
  families are invalid input. Quota exhaustion is ComputeLimit.
- An invalid supplied certificate produces no claim verdict or capability
  determination. Verification may accept another valid certificate later.

The original 1125 two-coordinate combinations are retained as a bounded
consistency/regression comparison to the pinned old implementation. Agreement
is not an independent implementation or general correctness proof.
