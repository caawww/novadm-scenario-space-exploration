import itertools
import random
from typing import List, Set, Dict

from tqdm import tqdm

from helpers import count_number_of_scenarios, are_mutually_exclusive
from model import Action, Scenario, NodeType, Alternative


def combine_scenarios(scenarios: List[Scenario]) -> Scenario:
    new_s = Scenario()
    for s in scenarios:
        new_s.alternatives.extend(s.alternatives)

    return new_s


def generate_random_scenario(node: Action, scenario: Scenario = None) -> Scenario:
    if scenario is None:
        scenario = Scenario()

    scenario.alternatives.append(Alternative(node, [node]))

    if not node.children:
        return scenario

    if node.node_type == NodeType.AND:
        for child in node.children:
            generate_random_scenario(child, scenario)

    elif node.node_type == NodeType.XOR:
        weights = [count_number_of_scenarios(child) for child in node.children]
        choice = random.choices(node.children, weights=weights, k=1)[0]
        generate_random_scenario(choice, scenario)

    return scenario


def generate_all_scenarios(node: Action) -> List[Scenario]:
    child_results = []

    if not node.children:
        child_results = [Scenario()]

    elif node.node_type == NodeType.XOR:
        for child in node.children:
            child_results.extend(generate_all_scenarios(child))

    elif node.node_type == NodeType.AND:
        child_lists = [generate_all_scenarios(child) for child in node.children]

        child_results = []
        for scenario_tuple in itertools.product(*child_lists):
            child_results.append(combine_scenarios(scenario_tuple))

    if node.subjects or node.approaches or node.features:
        current_alt = Alternative(node, [node])

        for scenario in child_results:
            scenario.alternatives.insert(0, current_alt)

    return child_results


def get_leaf_nodes(node: Action) -> List[Action]:
    if not node.children:
        return [node]

    leaves = []
    for child in node.children:
        leaves.extend(get_leaf_nodes(child))
    return leaves


def get_all_n_tuples(leaf_nodes, n: int = 2) -> Set[frozenset]:
    all_targets = set()

    if n > 1:
        for combo in itertools.combinations(leaf_nodes, n):

            for a, b in itertools.combinations(combo, 2):
                if are_mutually_exclusive(a, b):
                    break

            else:
                ids = [leaf.id for leaf in combo]
                all_targets.add(frozenset(ids))

    for leaf in leaf_nodes:
        all_targets.add(frozenset([leaf.id]))

    return all_targets


def get_parent_map(root: Action) -> Dict[str, Action]:
    parent_map = {}

    def _traverse(node: Action):
        for child in node.children:
            parent_map[child.id] = node
            _traverse(child)

    _traverse(root)
    return parent_map


def generate_scenario_from_leaves(root: Action, target_leaf_ids: Set[str], parent_map: Dict[str, Action]) -> Scenario:
    required_nodes = set()

    def find_node_by_id(n: Action, t_id: str):
        if n.id == t_id: return n
        for c in n.children:
            res = find_node_by_id(c, t_id)
            if res: return res
        return None

    for t_id in target_leaf_ids:
        node = find_node_by_id(root, t_id)
        if node:
            curr = node
            while curr:
                required_nodes.add(curr.id)
                curr = parent_map.get(curr.id)

    scenario = Scenario()

    def _fill_scenario(current_node: Action):
        scenario.alternatives.append(Alternative(current_node, [current_node]))

        if not current_node.children:
            return

        required_children = [c for c in current_node.children if c.id in required_nodes]

        if current_node.node_type == NodeType.AND:
            for child in current_node.children:
                _fill_scenario(child)

        elif current_node.node_type == NodeType.XOR:
            if required_children:
                choice = required_children[0]
                _fill_scenario(choice)
            else:
                choice = random.choice(current_node.children)
                _fill_scenario(choice)

    _fill_scenario(root)
    return scenario


def generate_randmised_testset(root: Action, n: int = 2, num_attempts: int = 100, verbose: bool = True) -> List[
    Scenario]:
    all_targets = get_all_n_tuples(get_leaf_nodes(root), n=n)

    parent_map = get_parent_map(root)

    covered_targets = set()
    generated_scenarios = []
    missing_targets = set(all_targets)

    if verbose:
        num_pairs = sum([1 if len(tar) == n else 0 for tar in all_targets])
        print(f"Target: {num_pairs} pairs + {len(all_targets) - num_pairs} leaves.")
        pbar = tqdm(total=len(all_targets))

    consecutive_fails = 0
    MAX_FAILS = 50

    while len(covered_targets) < len(all_targets) and consecutive_fails < MAX_FAILS:
        best_candidate = None
        best_new_found = set()

        for _ in range(num_attempts):
            cand = Scenario()
            generate_random_scenario(root, cand)

            cand_ids = {alt.scenario_selects.id for alt in cand.alternatives}
            found_here = set()

            size_cand = len(cand_ids)
            if len(missing_targets) < size_cand ** n / 2:
                for target in missing_targets:
                    if target.issubset(cand_ids):
                        found_here.add(target)
            else:
                if n > 1:
                    for subset in itertools.combinations(cand_ids, n):
                        tup = frozenset(subset)
                        if tup in missing_targets: found_here.add(tup)
                for item in cand_ids:
                    tup = frozenset([item])
                    if tup in missing_targets: found_here.add(tup)

            if len(found_here) > len(best_new_found):
                best_new_found = found_here
                best_candidate = cand

        if best_candidate and best_new_found:
            generated_scenarios.append(best_candidate)
            covered_targets.update(best_new_found)
            missing_targets -= best_new_found
            consecutive_fails = 0
            if verbose:
                pbar.update(len(best_new_found))
                pbar.set_postfix({"Scenarios": len(generated_scenarios)})

        else:
            consecutive_fails += 1

    if verbose: print(f'Manually creating {len(missing_targets)} targets - {missing_targets}')
    while missing_targets:
        target_to_fix = sorted(list(missing_targets), key=lambda x: str(list(x)))[0]
        required_ids = set(target_to_fix)

        cleanup_scenario = generate_scenario_from_leaves(root, required_ids, parent_map)

        cand_ids = {alt.scenario_selects.id for alt in cleanup_scenario.alternatives}
        found_here = set()

        for target in list(missing_targets):
            if target.issubset(cand_ids):
                found_here.add(target)

        if found_here:
            generated_scenarios.append(cleanup_scenario)
            covered_targets.update(found_here)
            missing_targets -= found_here
            if verbose: pbar.update(len(found_here))
        else:
            missing_targets.remove(target_to_fix)

    if verbose: pbar.close()

    if verbose: print(f'Missing {len(missing_targets)} targets - {missing_targets}')
    return generated_scenarios


def pad_to_complete_scenario(partial_leaf_set: set, root: Action) -> set:
    padded_set = set(partial_leaf_set)

    blacklist = set()
    for leaf in padded_set:
        for other_leaf in get_leaf_nodes(root):
            if are_mutually_exclusive(leaf, other_leaf):
                blacklist.add(other_leaf)

    def _pad_recursive(node: Action) -> bool:
        if not node.children:
            return node in padded_set or node not in blacklist

        active_children = []
        for child in node.children:
            child_leaves = get_leaf_nodes(child)
            if any(l in padded_set for l in child_leaves):
                active_children.append(child)

        if node.node_type == NodeType.AND:
            for child in node.children:
                if not _pad_recursive(child):
                    return False
            return True

        elif node.node_type == NodeType.XOR:
            if len(active_children) > 1:
                return False

            if len(active_children) == 1:
                return _pad_recursive(active_children[0])

            for child in node.children:
                snapshot = set(padded_set)
                if _pad_recursive(child):
                    child_leaves = get_leaf_nodes(child)
                    available_leaves = [l for l in child_leaves if l not in blacklist]

                    if available_leaves:
                        padded_set.add(available_leaves[0])
                        return True

                padded_set.clear()
                padded_set.update(snapshot)

            return False

    success = _pad_recursive(root)
    return padded_set if success else partial_leaf_set


def generate_static_greedy_testset(root: Action, n: int = 2) -> List[Scenario]:
    leaves = get_leaf_nodes(root)

    conflict_map: Dict[Action, Set[Action]] = {leaf: set() for leaf in leaves}
    for i in range(len(leaves)):
        for j in range(i + 1, len(leaves)):
            if are_mutually_exclusive(leaves[i], leaves[j]):
                conflict_map[leaves[i]].add(leaves[j])
                conflict_map[leaves[j]].add(leaves[i])

    all_targets: Set[frozenset] = get_all_n_tuples(leaves, n=n)

    scenarios_leaf_sets: List[Set[Action]] = []
    scenarios_conflict_sets: List[Set[Action]] = []

    covered_targets: Set[frozenset] = set()

    n_wise_targets = [t for t in all_targets if len(t) > 1]
    singleton_targets = [t for t in all_targets if len(t) == 1]

    random.shuffle(n_wise_targets)
    sorted_targets = n_wise_targets + singleton_targets

    for target in sorted_targets:
        if target in covered_targets:
            continue

        target_leaves: List[Action] = [
            leaf for leaf in leaves if leaf.id in target
        ]

        placed = False
        for idx, conflict_set in enumerate(scenarios_conflict_sets):
            if any(tl in conflict_set for tl in target_leaves):
                continue

            s_set = scenarios_leaf_sets[idx]
            for tl in target_leaves:
                s_set.add(tl)
                scenarios_conflict_sets[idx].update(conflict_map[tl])

            for combo in itertools.combinations(s_set, n):
                covered_targets.add(frozenset(leaf.id for leaf in combo))
            for leaf in s_set:
                covered_targets.add(frozenset([leaf.id]))

            placed = True
            break

        if not placed:
            new_set: Set[Action] = set(target_leaves)
            new_conflicts: Set[Action] = set()
            for tl in target_leaves:
                new_conflicts.update(conflict_map[tl])

            scenarios_leaf_sets.append(new_set)
            scenarios_conflict_sets.append(new_conflicts)
            covered_targets.add(target)

            for combo in itertools.combinations(new_set, min(n, len(new_set))):
                covered_targets.add(frozenset(leaf.id for leaf in combo))
            for leaf in new_set:
                covered_targets.add(frozenset([leaf.id]))

    covered_leaves: Set[Action] = set().union(*scenarios_leaf_sets) if scenarios_leaf_sets else set()
    for leaf in leaves:
        if leaf not in covered_leaves:
            scenarios_leaf_sets.append({leaf})

    completed_leaf_sets = [
        pad_to_complete_scenario(s_set, root) for s_set in scenarios_leaf_sets
    ]

    final_scenarios: List[Scenario] = []
    for s_set in completed_leaf_sets:
        scenario = Scenario()
        scenario.alternatives = [Alternative(leaf, [leaf]) for leaf in s_set]
        final_scenarios.append(scenario)

    return final_scenarios
