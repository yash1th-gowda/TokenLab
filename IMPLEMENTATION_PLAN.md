# TokenLab Implementation Plan

1. Establish the `TokenLab` package, Python 3.11-compatible dependencies,
   logging, and pytest structure without changing the existing demo scripts.
2. Implement reusable statistical analysis for character and positional
   frequencies, digit/letter distribution, Shannon entropy, repeated n-grams,
   and offline Monte Carlo comparisons; verify each behavior with focused tests.
3. Implement cryptographic demonstrations for `secrets`, a clearly labeled
   non-cryptographic Mersenne Twister, UUID versions 1/4/5, HMAC-SHA256, and
   Base36; verify deterministic and validation behavior.
4. Implement an in-memory synthetic redemption store with expiry, atomic
   single-use redemption, replay prevention, and per-client rate limiting;
   verify concurrency and boundary cases.
5. Add CSV/terminal reporting, experiment metadata, and optional chart export;
   verify exported data and generated files.
6. Add the menu-driven CLI and end-to-end tests, then run the complete pytest
   suite and confirm the documented offline-only behavior.

All generated redemption data is synthetic and local to the process. The
toolkit will not submit tokens, guess codes, contact external services, or
include production secrets.
