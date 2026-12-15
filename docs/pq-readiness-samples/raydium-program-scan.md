# Post-quantum readiness scan

**Address:** 675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8
**Owner:** BPFLoaderUpgradeab1e11111111111111111111111
**Executable (a program):** yes

## 1 flag(s) — cryptography that will need replacing

### ⚑ Live upgrade authority

An Ed25519 key can replace this program's code at any time. It carries the same quantum exposure as any account key; moving it to a post-quantum account when those ship removes this path.

*upgrade authority: FytDrVzDybM1TwFQPGb8qaxZR7dBCzNeqT3vtQsceZQK*

## Notes

### Program ID is an Ed25519 public key

A program's address is a public key, but programs do not sign with it. What controls a program is its upgrade authority (below).

## What this scan does not say

This scan never certifies an account as quantum-safe or quantum-proof. A scan with no flags means none of the patterns it looks for matched — nothing more.

No quantum computer today can break Ed25519. Solana's published plan targets post-quantum account security on mainnet by March 31, 2027; this scan is about knowing what you hold before migration opens.

## Sources

- Solana RPC getAccountInfo on 675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8 (keyless)
