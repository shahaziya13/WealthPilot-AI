from .models import StressScenario

def default_scenarios() -> list[StressScenario]:
    """Illustrative deterministic shocks; not historical event reconstructions."""
    return [
        StressScenario(
            "GLOBAL_EQUITY_SELL_OFF",
            "Global equity sell-off",
            "Severe equity repricing with a flight to quality.",
            {
                "indian_equity": -0.30,
                "international_equity": -0.35,
                "indian_fixed_income": 0.03,
                "international_fixed_income": 0.02,
                "alternatives": -0.12,
                "cash": 0.00,
            },
            "SEVERE",
        ),
        StressScenario(
            "INFLATION_RATE_SHOCK",
            "Inflation and rate shock",
            "Rising inflation and interest rates pressure bonds and risk assets.",
            {
                "indian_equity": -0.18,
                "international_equity": -0.15,
                "indian_fixed_income": -0.12,
                "international_fixed_income": -0.10,
                "alternatives": 0.04,
                "cash": 0.00,
            },
            "HIGH",
        ),
        StressScenario(
            "LIQUIDITY_CRUNCH",
            "Liquidity crunch",
            "Broad risk-asset drawdown with a larger shock to alternatives.",
            {
                "indian_equity": -0.22,
                "international_equity": -0.25,
                "indian_fixed_income": -0.06,
                "international_fixed_income": -0.07,
                "alternatives": -0.28,
                "cash": 0.00,
            },
            "SEVERE",
        ),
        StressScenario(
            "CURRENCY_AND_GLOBAL_RISK",
            "Currency and global risk shock",
            "International risk assets and domestic equities reprice.",
            {
                "indian_equity": -0.14,
                "international_equity": -0.24,
                "indian_fixed_income": -0.02,
                "international_fixed_income": -0.05,
                "alternatives": -0.10,
                "cash": 0.00,
            },
            "HIGH",
        ),
    ]
