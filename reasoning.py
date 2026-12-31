"""Transparent decision policy for apparel-v1. Thresholds are triage heuristics."""


def interpret(t, active, peers, joint, category, product):
    i = t["id"]
    n, yp = active[-1]["n"], active[-1]["yes"]
    x = active.get(i, dict(n=0, yes=0))
    m, y = x["n"], x["yes"]
    peer_total = peers[-1]["n"]
    k = peers.get(i, dict(n=0))["n"]
    delta = 100 * (y / m - (yp - y) / (n - m)) if 0 < m < n else None
    excess = 100 * (m / n - k / peer_total) if peer_total else None
    owner = "Category manager" if category else "Quality manager"
    action = (
        t["next_test"]
        or "Read the full passage and identify which feature the customer is reacting to. Verify any reported behaviour against orders."
    )
    metric = t["metric"] or "Independent review labels and linked order records"
    conflict = joint.get((i, {4: 5, 5: 4, 6: 7, 7: 6}.get(i)), 0)
    caution = "Wording can be ambiguous. The association cannot establish cause."
    if conflict:
        caution = f"{conflict} of {m} also mention the opposite direction. Check who wore which size, what was compared and whether the fit changed after an exchange."
    if not m:
        headline = "No matching evidence in this selection"
        action = "Review unmatched wording before drawing a conclusion."
        metric = "Manual checks of untagged reviews"
    elif m < 30 or n - m < 30:
        headline = "Read individual cases before generalising"
        action = (
            "Verify the passages first. If supported, " + action[0].lower() + action[1:]
        )
    elif t["kind"] == "Check":
        if excess is not None and excess >= 3 and delta <= -5:
            headline = "Prioritise this issue for a targeted check"
        elif delta <= -5:
            headline = "Investigate the recommendation gap"
        else:
            headline = "Check the wording before escalating"
        if i in (4, 5) and category:
            action = "Compare actual measurements with the size guide. Check size-level exchanges, then pilot a fit note before changing the cut."
    elif t["kind"] == "Keep":
        headline = (
            "Test what to preserve"
            if delta >= 5
            else "Separate praise from mixed experiences"
        )
    elif t["kind"] == "Request":
        headline = "Validate demand before committing inventory"
    else:
        headline = "Identify which feature prompted this response"
    return dict(
        headline=headline,
        owner=owner,
        action=action,
        measure=metric,
        caution=caution,
        opposite_mentions=conflict,
        peer_gap_pp=excess,
        recommendation_gap_pp=delta,
    )
