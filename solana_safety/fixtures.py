"""Known mints. These are public constants (the tokens themselves), not
results — every figure about them is fetched live, never hard-coded.
Dec 11 runs the full live-fixture pass against these.
"""

# Wrapped SOL — the canonical known-good token on Solana.
WSOL_MINT = "So11111111111111111111111111111111111111112"

# USD Coin on Solana — known-good stablecoin.
USDC_SOL_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

KNOWN_GOOD = {
    WSOL_MINT: "Wrapped SOL",
    USDC_SOL_MINT: "USD Coin",
}
