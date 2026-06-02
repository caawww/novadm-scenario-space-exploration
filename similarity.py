from collections import Counter
from statistics import mean
from typing import List, Set

from helpers import get_scenario_ids
from model import Scenario


def calculate_jaccard_similarity(ts1: List[Scenario], ts2: List[Scenario]) -> float:
    """
    Calculates how many exact scenarios are shared between the two sets.
    """
    sig1 = {frozenset(get_scenario_ids(s)) for s in ts1}
    sig2 = {frozenset(get_scenario_ids(s)) for s in ts2}

    intersection = len(sig1.intersection(sig2))
    union = len(sig1.union(sig2))

    return intersection / union if union > 0 else 0.0


def scenario_distance(s1_leaves: Set[int], s2_leaves: Set[int]) -> float:
    intersection = len(s1_leaves.intersection(s2_leaves))
    union = len(s1_leaves.union(s2_leaves))

    return 1.0 - (intersection / union) if union > 0 else 1.0


def calculate_structural_similarity(ts1: List[Scenario], ts2: List[Scenario]) -> float:
    """
    Calculates the 'Chamfer Distance' between two test sets.
    For every scenario in Set A, find the closest scenario in Set B,
    and average those distances.
    """
    s1_sigs = [set(get_scenario_ids(s)) for s in ts1]
    s2_sigs = [set(get_scenario_ids(s)) for s in ts2]

    forward_distances = [min([scenario_distance(s1, s2) for s2 in s2_sigs]) for s1 in s1_sigs]

    backward_distances = [min([scenario_distance(s2, s1) for s1 in s1_sigs]) for s2 in s2_sigs]

    return 1.0 - (mean(forward_distances) + mean(backward_distances)) / 2


def calculate_feature_bias_match(ts1: List[Scenario], ts2: List[Scenario]) -> float:
    """
    Calculates how similarly the two test sets distribute their feature selections.
    """
    counts1 = Counter()
    for s in ts1:
        counts1.update(get_scenario_ids(s))

    counts2 = Counter()
    for s in ts2:
        counts2.update(get_scenario_ids(s))

    all_features = set(counts1.keys()).union(set(counts2.keys()))

    if not all_features:
        return 1.0

    len1, len2 = len(ts1), len(ts2)
    diff_sum = 0.0

    for f in all_features:
        freq1 = counts1[f] / len1 if len1 > 0 else 0.0
        freq2 = counts2[f] / len2 if len2 > 0 else 0.0

        diff_sum += abs(freq1 - freq2)

    avg_diff = diff_sum / len(all_features)

    return 1.0 - avg_diff


def compare_testsets(ts1: List[Scenario], ts2: List[Scenario], verbose=True) -> tuple[float, float, float]:
    if verbose: print(f"Sizes:                         {len(ts1)} vs {len(ts2)}")

    j_sim = calculate_jaccard_similarity(ts1, ts2)
    if verbose: print(f"Exact Similarity (Jaccard):    {j_sim:.4f}")

    struct_sim = calculate_structural_similarity(ts1, ts2)
    if verbose: print(f"Structural Similarity:         {struct_sim:.4f}")

    bias_match = calculate_feature_bias_match(ts1, ts2)
    if verbose: print(f"Feature Bias Match:            {bias_match:.4f}")

    return j_sim, struct_sim, bias_match
