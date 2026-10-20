# calculator.py
# Handles grade calculations: current final grade and goal-seeking (required score).

def calculate_final_grade(components):
    """
    Calculate the current final grade based on completed components only.
    Each component is a dict with keys: weight_percent, score_obtained, is_completed.
    """
    total = 0
    for component in components:
        if component["is_completed"]:
            total += component["weight_percent"] * component["score_obtained"] / 100
    return round(total, 2)


def calculate_required_score(components, target_grade):
    """
    Calculate the minimum average score needed on the remaining (incomplete)
    components to reach the target final grade.

    Returns a dictionary with a 'status' key:
    - "already_achieved": target is already reached or exceeded
    - "no_components_left": no remaining components, target not reached
    - "unrealistic": required score is above 100 (not possible)
    - "achievable": required score is between 0 and 100
    """
    completed_earned = 0
    remaining_weight = 0

    for component in components:
        if component["is_completed"]:
            completed_earned += component["weight_percent"] * component["score_obtained"] / 100
        else:
            remaining_weight += component["weight_percent"]

    if remaining_weight == 0:
        if completed_earned >= target_grade:
            return {"status": "already_achieved", "current_grade": round(completed_earned, 2)}
        else:
            return {"status": "no_components_left", "current_grade": round(completed_earned, 2)}

    needed_points = target_grade - completed_earned
    required_score = (needed_points / remaining_weight) * 100

    if required_score <= 0:
        return {"status": "already_achieved", "current_grade": round(completed_earned, 2)}
    elif required_score > 100:
        return {"status": "unrealistic", "required_score": round(required_score, 2)}
    else:
        return {"status": "achievable", "required_score": round(required_score, 2)}