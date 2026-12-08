# Claim-relative preservation under representation changes: geographic zone binding

Research note; not an amendment to WCC or the Model.

Let X be a declared set of admissible states, T a deterministic observation projection, and P a Boolean target proposition. P is determined by T on X iff P is constant on every nonempty fiber of T. Necessity follows by taking two states with equal T and opposite P. Sufficiency follows by defining a function on the image of T using the common truth value in each fiber. This is a mathematical observation under the declared model, not an empirical completeness claim.

Let A and B be distinct zone-file byte strings with equal parsed coordinate arrays. Fix the observation point, encoding rules, boundary and uncertainty predicate, and all other context. The proposition that the point satisfies that geometry is invariant between A and B. The proposition that the prover used exact bytes A is not. The pair is an ambiguity witness for byte identity when only geometry is exposed. It is not an ambiguity witness for membership under the fixed predicate.

A trusted verifier can derive both geometry and SHA-256 from its policy file and report the digest of that file after checking the expected geometry. This establishes a different proposition about verifier appraisal, not retrospective knowledge of the prover's bytes. A digest itself identifies bytes only under the applicable cryptographic assumptions and trusted binding. A positive physical-residency conclusion additionally requires authenticated observation, time, subject association and policy.

This illustrates claim-relative preservation and non-amplification. It does not establish a refinement theorem for WCC, validate all Preservation Ceiling formulations, or imply that WEXP Core's execution-specific domain includes geographic claims. No external participation or endorsement is claimed.

Public source context: https://github.com/ramkri123/ietf-tpm-geofencing-rats/pull/3 ; https://github.com/ietf-rats-wg/geographicresult/pull/24 ; https://github.com/ietf-rats-wg/geographicresult/pull/25 . Engineering package: https://github.com/WEXP-dev/wexp-interop/tree/9020b2daac55e813e29ce34fe57051c88dfed07a/docs/reviews/vpea-zone-binding-001 . Public replay matched 26 expected cases in each of four executions; this is not independent interop.

Copyright 2026 Mikhail Sergeev. Licensed under CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ .
