# Limits

## fixed-capacity
- Value: 128
- Why: The current heap-free profile reserves fixed inline arrays. This is an implementation choice, not a standard requirement; caller-sized or growing storage remains an open architecture issue.
- At the limit: Admission beyond the configured capacity returns Full; capacities above 128 are rejected.

## integer-identity
- Value: 9223372036854775807
- Why: The signed 64-bit INTEGER representation cannot issue a larger positive identity without overflow.
- At the limit: New identities are refused rather than reused or wrapped.
