"""Aggregate diagnostic for synthetic lab records only."""


def evaluate_fairness(records, threshold):
    totals = {}
    shortlisted = {}
    for row in records:
        group = row["group"]
        totals[group] = totals.get(group, 0) + 1
        passed = int(row["score"] >= threshold)
        shortlisted[group] = shortlisted.get(group, 0) + passed

    rates = {g: round(shortlisted[g] / totals[g], 3) for g in totals}
    highest = max(rates.values(), default=0.0)
    ratio = round(min(rates.values()) / highest, 3) if highest else 1.0
    return {
        "selection_rates": rates,
        "impact_ratio": ratio,
        "passes_four_fifths": ratio >= 0.8,
    }
