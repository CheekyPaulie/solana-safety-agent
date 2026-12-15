# Post-quantum readiness scan

**Address:** A7w7XCqj966UJhVeKoWYRd5xUQ2JrMKXGm2bXySoDVA4
**Owner:** 11111111111111111111111111111111
**Executable (a program):** no

## 1 flag(s) — cryptography that will need replacing

### ⚑ Ordinary Ed25519 account key

This address is a regular Solana public key, and Solana signatures today use Ed25519, an elliptic-curve scheme. A sufficiently powerful quantum computer running Shor's algorithm could work the private key back out of a public key — and this public key is visible to everyone, because it is the address itself. Nothing is broken today; this is the key that will need a post-quantum replacement or a migration path.

## What this scan does not say

This scan never certifies an account as quantum-safe or quantum-proof. A scan with no flags means none of the patterns it looks for matched — nothing more.

No quantum computer today can break Ed25519. Solana's published plan targets post-quantum account security on mainnet by March 31, 2027; this scan is about knowing what you hold before migration opens.

## Sources

- Solana RPC getAccountInfo on A7w7XCqj966UJhVeKoWYRd5xUQ2JrMKXGm2bXySoDVA4 (keyless)
