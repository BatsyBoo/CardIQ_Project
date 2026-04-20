CARD_RATES = {
    "HDFC Regalia": {
        "travel": 5.0, "dining": 3.0, "grocery": 2.0,
        "gas_transport": 1.0, "entertainment": 2.0,
        "shopping_net": 2.0, "health_fitness": 1.0, "misc": 1.0
    },
    "SBI Cashback Card": {
        "shopping_net": 5.0, "grocery": 5.0, "dining": 2.0,
        "travel": 2.0, "gas_transport": 1.0, "entertainment": 2.0,
        "health_fitness": 1.0, "misc": 1.0
    },
    "Axis Flipkart Card": {
        "shopping_net": 5.0, "grocery": 4.0, "dining": 1.5,
        "travel": 1.5, "gas_transport": 1.0, "entertainment": 1.5,
        "health_fitness": 1.0, "misc": 1.0
    },
    "ICICI Amazon Pay": {
        "shopping_net": 5.0, "grocery": 2.0, "dining": 2.0,
        "travel": 2.0, "gas_transport": 1.0, "entertainment": 2.0,
        "health_fitness": 1.0, "misc": 1.0
    },
    "Standard Chartered Manhattan": {
        "grocery": 5.0, "dining": 3.0, "shopping_net": 2.0,
        "travel": 2.0, "gas_transport": 1.0, "entertainment": 2.0,
        "health_fitness": 1.0, "misc": 1.0
    },
}

def recommend_card(predicted_spend_by_category: dict) -> dict:
    results = {}
    for card, rates in CARD_RATES.items():
        total_cashback = 0
        breakdown = {}
        for cat, amount in predicted_spend_by_category.items():
            rate = rates.get(cat, 1.0) / 100
            cb = round(amount * rate, 2)
            breakdown[cat] = cb
            total_cashback += cb
        results[card] = {
            "total_cashback": round(total_cashback, 2),
            "breakdown": breakdown
        }
    return dict(sorted(results.items(),
                       key=lambda x: x[1]["total_cashback"], reverse=True))
