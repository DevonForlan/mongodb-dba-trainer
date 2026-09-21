"""M18C Practical DBA Evaluation: scores an incident attempt based on its action timeline.

Deliberately kept fully separate from `app/services/readiness.py` (Certification
Readiness) and shares no scoring logic with it — this module grades "how well was
this particular incident handled" (diagnosis order, whether evidence was gathered
before acting, whether the actions taken were correct, whether unnecessary/risky
actions were avoided, whether the fix was verified afterward, and whether the
system actually recovered), not an exam score or pass rate. **Explicitly not
claimed to be an official MongoDB DBA competency score** — it's just this
trainer's own internal evaluation, shown to the user in the Post-Incident Review.
"""

from __future__ import annotations

DISCLAIMER = (
    "This is an internal Practical DBA evaluation for this trainer — "
    "it is not an official MongoDB certification score or assessment."
)


def evaluate_timeline(incident: dict, timeline: list[dict], success_conditions_met: bool) -> dict:
    observe_indices = [i for i, e in enumerate(timeline) if e["type"] == "observe"]
    action_indices = [i for i, e in enumerate(timeline) if e["type"] == "action"]
    actions_taken_ids = {timeline[i]["id"] for i in action_indices}

    criteria = []

    # 1. Diagnosis: was at least one observation made before the first action?
    first_action_index = action_indices[0] if action_indices else None
    diagnosed_first = first_action_index is None or any(i < first_action_index for i in observe_indices)
    criteria.append(
        {
            "criterion": "Diagnosis",
            "passed": diagnosed_first,
            "detail": (
                "You gathered evidence before taking any action."
                if diagnosed_first
                else "You took an action before observing anything — diagnose first, then act."
            ),
        }
    )

    # 2. Evidence Gathering: at least the minimum number of observations this incident requires.
    min_observations = incident.get("min_observations_before_action", 1)
    enough_evidence = len(observe_indices) >= min_observations
    criteria.append(
        {
            "criterion": "Evidence Gathering",
            "passed": enough_evidence,
            "detail": f"You ran {len(observe_indices)} observation(s) (recommended at least {min_observations}).",
        }
    )

    # 3. Correct Action: was at least one action marked as "correct" for this incident taken?
    correct_action_ids = set(incident.get("correct_action_ids", []))
    correct_action_taken = bool(correct_action_ids & actions_taken_ids) if correct_action_ids else True
    criteria.append(
        {
            "criterion": "Correct Action",
            "passed": correct_action_taken,
            "detail": (
                "You took the action this incident is designed around."
                if correct_action_taken
                else "You didn't take the action this incident is designed around — see the debrief for what was expected."
            ),
        }
    )

    # 4. Avoided Unnecessary Risk: was any action marked as risky for this incident taken?
    risky_action_ids = set(incident.get("risky_action_ids", []))
    risky_taken = sorted(actions_taken_ids & risky_action_ids)
    criteria.append(
        {
            "criterion": "Avoided Unnecessary Risk",
            "passed": len(risky_taken) == 0,
            "detail": (
                "No unnecessary or risky actions were taken."
                if not risky_taken
                else f"Unnecessary/risky action(s) taken: {', '.join(risky_taken)} — see the debrief for why."
            ),
        }
    )

    # 5. Verification: was another observation made after the last action to confirm the outcome?
    last_action_index = action_indices[-1] if action_indices else None
    verified_after = last_action_index is None or any(i > last_action_index for i in observe_indices)
    criteria.append(
        {
            "criterion": "Verification",
            "passed": verified_after,
            "detail": (
                "You checked the system's state after acting."
                if verified_after
                else "You didn't observe the system again after your last action — always verify a fix worked."
            ),
        }
    )

    # 6. Recovery: whether the success_conditions were actually met in the end.
    criteria.append(
        {
            "criterion": "Recovery",
            "passed": success_conditions_met,
            "detail": (
                "The incident's success conditions were met — the system recovered."
                if success_conditions_met
                else "The incident's success conditions were not met by the end of this attempt."
            ),
        }
    )

    passed_count = sum(1 for c in criteria if c["passed"])
    return {
        "disclaimer": DISCLAIMER,
        "criteria": criteria,
        "score": f"{passed_count}/{len(criteria)}",
        "resolved": success_conditions_met,
    }
