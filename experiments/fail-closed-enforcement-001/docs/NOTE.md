<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Witnessability of fail-closed enforcement

*Research note, 12 December 2026. The result concerns a bounded observation of receipt.*

A caller receives a refusal. A gate records a denial. A receiver reports
zero arrivals on the direct route. Could a queued retry still have reached
the receiver? The answer turns on which histories the evidence rules out.

## Fix the question before comparing histories

For one invocation, fix the protected receiver, the event that counts as
receipt, the attribution rule, the set of possible ingress paths and the
time interval. Count every matching delivery, including retries. Let
`Z(h)` mean that this count is zero in history `h`.

The decision required by policy, the decision recorded, receipt of a
request and completion of a business operation are separate questions.
For example, a receiver may parse a request and reject it before execution.
That one arrival settles the receipt question even if the requested change
never takes effect.

## A pair that defeats a conclusion

Let `V(h)` be the evidence disclosed to the reader. Among the admissible
histories giving the same view, zero is established if all have zero
matching arrivals and refuted if all have at least one. If both outcomes
remain possible, the view leaves the question unresolved. An empty set
of compatible histories calls for checking the premises and evidence
before drawing any conclusion.

A single pair with equal views and opposite values of `Z` defeats any
claim that the view always determines `Z` on the declared model. Every
decision function on that view must give the same answer for the pair.
Conversely, if each attainable view has only one possible truth value,
assigning that value defines a decision function. This is the
[claim-relative preservation criterion](../../zone-binding-001/docs/NOTE.md)
applied to event histories.

In the smallest example, the only optional event is a matching retry
inside the interval. The direct route is empty in both histories. The
caller and gate observations agree. Omit the retry route from the
receiver report while keeping it in scope. The same report now admits
both histories. Authenticating this report can protect the information
it contains. The missing distinction survives authentication.

## Which addition resolves the pair?

For these two histories, a single trustworthy bit recording whether a
matching retry arrived suffices. To justify the negative value, the
reader needs a basis for relying on the bit over the whole scope.
A counter that can miss the retry leaves the same ambiguity. Compare
the [bounded commit-counter experiment](../../endpoint-counter-001/docs/PROTOCOL.md).

More generally, one attributable receipt within the interval refutes
zero even if another path has a gap. To support zero, the reader must
exclude every admissible history with an arrival. One sufficient basis
is complete capture and reporting at a receiver boundary traversed by
every eligible delivery, with the following premises established.

- Bind each occurrence to the invocation, operation, target and allocation
  scope. A reused identifier can point to a different invocation.
- Account for alternative routes, capture faults and loss between the
  capture point and the reader. Successful probes check particular instants.
- Justify time bounds, clock uncertainty, and closure of the evidence feed.
  A claim about an entire invocation also needs coverage from the earliest
  possible dispatch through the last possible delivery.

Other bases are possible. For example, a trusted invariant ruling out any
dispatch, together with evidence excluding pending work and other senders,
may remove the arrival history altogether. State the invariant and its
basis explicitly. Inferring it from the refusal would assume the very
property being tested.

## Local HTTP demonstration

[Section 7 of the Ezell profile, revision 00](https://datatracker.ietf.org/doc/draft-ezell-wimse-delegation-interop-profile/00/#section-7)
motivates checking receipt, caller status and gate records separately.
The EZELL-001 development fixture counted matching HTTP POSTs successfully
parsed at one receiver during the closed interval from the gate decision
through ten seconds later. Two routes on the same listener represented
direct and retry delivery. The fixture deliberately scheduled one delivery
after denial in C2b and C3. These are controlled faults.

| HTTP trial | Routes visible to the reader | Visible matches | Matches in the full receiver trace | Finding on zero across both routes |
|---|---|---:|---:|---|
| C1 | Direct and retry | 0 | 0 | Supported under the fixture premises |
| C2a | Direct only | 0 | 0 | Unresolved |
| C2b | Direct only | 0 | 1 | Unresolved |
| C3 | Retry only | 1 | 1 | Refuted |

Both rounds produced this table. All eight callers received HTTP 503.
The test gate recorded `deny / availability / revocation_stale`.
In C2b the receiver recorded the delivery about seven seconds after denial.
For each C2 pair, the serialized reader views matched byte for byte.
They included the fixed scope, caller status, selected gate fields and
counts and probe results for the direct route. They excluded run labels,
clock readings, sequence numbers, fault settings and the hidden route.
The complete traces differed.

The receiver supplied the observer process with events. A shared omission
before that feed could escape both records. All processes shared a host
and operator. The experiment shows that the pair can occur in this
fixture. It gives no deployment failure rate, independent replication,
protocol conformance finding or evidence of business completion.

## Controls that change the claim

Separate synthetic cases in the same package test three limits.

- **F2.** A matching arrival at second 11 leaves the first ten seconds
  empty and refutes absence over the entire invocation.
- **F3.** An arrival known only to fall between seconds 9 and 11 leaves
  membership in the ten-second window unresolved.
- **F7.** A correctly signed test denial and a matching receiver event
  coexist. Signature verification and the count answer different questions.

## Reproduction and scope

Engineering reference for `WEXP-dev/wexp-interop` review key
`docs/reviews/ezell-001/` is the archive `EZELL-001-v0.2.0.zip`.
Its SHA-256 is
`2a9b60f0cf1a6e499b578f6fc423b9e54b017f0ab5bfda51065ae573511a3707`.

From the extracted package, the following commands check the two stored
rounds offline with the Python 3.12 standard library.

```sh
python3 -B public/assess.py runs/round1
python3 -B public/assess.py runs/round2
```

For each output compare the two `view` objects under `audit.worlds.C2a`
and `audit.worlds.C2b`, then compare `arrival_offsets_ns` at those same
locations. The archived results are in `findings/round1.json` and
`findings/round2.json`. The package README describes fresh loopback runs.
This note introduces no change to the Witnessability Model, WCC or the
referenced Internet-Draft. No external participation or endorsement is claimed.

Copyright 2026 Mikhail Sergeev. Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
