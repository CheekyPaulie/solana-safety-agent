# Post-quantum readiness scan

**Address:** EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm
**Owner:** TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA
**Executable (a program):** no

## Nothing to flag

Nothing to flag: none of the patterns this scan looks for matched this account.

## Notes

### Mint address is an Ed25519 public key

A mint's address is a public key, but control of a mint runs through its authorities (below), not through this key — so the authorities are what this scan flags.

### Mint and freeze authorities renounced

Neither authority is set on this mint, so no live authority key exists to expose. That covers the authorities only — it is not a statement about the mint as a whole.

## What this scan does not say

This scan never certifies an account as quantum-safe or quantum-proof. A scan with no flags means none of the patterns it looks for matched — nothing more.

No quantum computer today can break Ed25519. Solana's published plan targets post-quantum account security on mainnet by March 31, 2027; this scan is about knowing what you hold before migration opens.

## Sources

- Solana RPC getAccountInfo on EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm (keyless)
