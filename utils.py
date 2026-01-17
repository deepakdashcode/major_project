def build_summary(investments):
    total_invested = sum(inv["amount_invested"] for inv in investments)

    return {
        "total_invested": round(total_invested, 2),
        "total_investments": len(investments)
    }
