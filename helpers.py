import re
from math import prod, floor, ceil
from typing import List, Tuple

from model import Action, Subject, Feature, Approach, NodeType, Scenario


def parse_ndm_file(content: str) -> Action:
    lines = content.split('\n')

    global_root = Action(name='ROOT', node_type=NodeType.AND)

    stack = [(-1, global_root)]

    for line in lines:
        clean_line = line.split('%%')[0].rstrip()
        if not clean_line.strip():
            continue

        indent = len(clean_line) - len(clean_line.lstrip())
        stripped = clean_line.strip()

        node_type = None
        if stripped.startswith('+'):
            node_type = NodeType.AND
        elif stripped.startswith('-'):
            node_type = NodeType.XOR

        if not node_type:
            continue

        match = re.search(r'\[(.*?)\]', stripped)
        if not match:
            continue

        raw_content = match.group(1).strip()

        aspect_obj = None
        action_name = ''
        children_to_add = []

        expansion_match = re.search(r'^([^:]+):\s*([^=]+)\s*=\s*\((.+)\)$', raw_content)

        if expansion_match:
            kind = expansion_match.group(1).strip().lower()
            name = expansion_match.group(2).strip()
            values_block = expansion_match.group(3)

            action_name = ''

            new_node = Action(name=action_name, node_type=node_type)

            options = [v.strip() for v in values_block.split(';')]

            for opt in options:
                child_full_name = f"{kind}: {name}={opt}"

                child_aspect = None
                if kind == 'subject':
                    child_aspect = Subject(f"{name} = {opt}")
                elif kind == 'feature':
                    child_aspect = Feature(f"{name} = {opt}")
                elif kind == 'approach':
                    child_aspect = Approach(f"{name} = {opt}")

                child_node = Action(name=child_full_name, node_type=NodeType.AND, aspect=child_aspect)
                children_to_add.append(child_node)

        else:
            parts = [p.strip() for p in raw_content.split(',')]
            for part in parts:
                if ':' in part:
                    key, val = part.split(':', 1)
                    key = key.lower().strip()
                    val = val.strip()

                    action_name = f'{key}: {val}'

                    if key == 'subject':
                        aspect_obj = Subject(val)
                    elif key == 'feature':
                        aspect_obj = Feature(val)
                    elif key == 'approach':
                        aspect_obj = Approach(val)
                    break

            new_node = Action(name=action_name, node_type=node_type, aspect=aspect_obj)

        while stack and stack[-1][0] >= indent:
            stack.pop()

        if stack:
            parent = stack[-1][1]
            parent.add_children(new_node)
            stack.append((indent, new_node))
        else:
            global_root.add_children(new_node)
            stack.append((indent, new_node))

        for child in children_to_add:
            new_node.add_children(child)

    return global_root


def count_number_of_scenarios(node: Action) -> int:
    if not node.children:
        return 1

    if node.node_type == NodeType.AND:
        return prod([count_number_of_scenarios(child) for child in node.children])

    if node.node_type == NodeType.XOR:
        return sum([count_number_of_scenarios(child) for child in node.children])

    raise NotImplementedError


def are_mutually_exclusive(action_a: Action, action_b: Action) -> bool:
    if action_a.id == action_b.id:
        return False

    curr_a = action_a
    curr_b = action_b

    while curr_a.depth > curr_b.depth:
        curr_a = curr_a.parent

    while curr_b.depth > curr_a.depth:
        curr_b = curr_b.parent

    while curr_a and curr_b and curr_a.id != curr_b.id:
        curr_a = curr_a.parent
        curr_b = curr_b.parent

        if curr_a and curr_b and curr_a.id == curr_b.id:
            return curr_a.node_type == NodeType.XOR

    return False


def print_scenario(scenario: Scenario):
    for alt in scenario.alternatives:
        sel = alt.scenario_selects
        for sub in sel.subjects: print(f'\n    Subject:  {sub.name}')
        for app in sel.approaches: print(f'   Approach:  {app.name}')
        for fea in sel.features: print(f'    Feature:  {fea.name}')


def get_scenario_ids(scenario: Scenario) -> List[int]:
    ids = []
    for alt in scenario.alternatives:
        action = alt.scenario_selects
        if not action.children:
            ids.append(action.id)

    return ids


def print_scenario_summary(scenarios: List[Scenario], print_first_n: int = 1000):
    print(f'Total Scenarios Generated: {len(scenarios):,}\n')

    for i, scen in enumerate(scenarios[:print_first_n]):
        features = []
        for alt in scen.alternatives:
            sel = alt.scenario_selects
            if sel.features:
                features.append(f'[F] {sel.features[0].name}')
            elif sel.approaches:
                features.append(f'[A] {sel.approaches[0].name}')
            elif sel.subjects:
                features.append(f'[S] {sel.subjects[0].name}')

        print(f'{i + 1:5}: ' + ' -> '.join(features))


def print_scenario_ids_summary(scenarios: List[Scenario], print_first_n: int = 1000):
    print(f'Total Scenarios Generated: {len(scenarios):,}\n')

    for i, scen in enumerate(scenarios[:print_first_n]):
        ids = get_scenario_ids(scen)

        print(ids)


def print_header(t: str, line_length: int = 80):
    t = ' ' + t + ' '
    print()
    print('-' * line_length)
    print('-' * floor((line_length - len(t)) / 2) + t + '-' * ceil((line_length - len(t)) / 2))
    print('-' * line_length)
    print()


def print_tree(action: Action, level=0):
    indent = '\t' * level
    symbol = '+' if action.node_type == NodeType.AND else '-'
    n_of_scenarios = count_number_of_scenarios(action)
    print(f'<{action.id:3}> {indent}{symbol} [{action.name}]  %% {n_of_scenarios:,}')
    for child in action.children:
        print_tree(child, level + 1)


def is_scenario_valid(scenario: Scenario, root: Action) -> Tuple[bool, str]:
    leaf_actions = []
    for alt in scenario.alternatives:
        action = alt.scenario_selects
        if not action.children:
            leaf_actions.append(action)

    leaf_ids = {action.id for action in leaf_actions}

    for i in range(len(leaf_actions)):
        for j in range(i + 1, len(leaf_actions)):
            if are_mutually_exclusive(leaf_actions[i], leaf_actions[j]):
                return False, f"Conflict Violation: {leaf_actions[i].name} and {leaf_actions[j].name} are mutually exclusive."

    def evaluate_tree_completeness(node: Action) -> set:
        if not node.children:
            return {node.id} if node.id in leaf_ids else set()

        if node.node_type == NodeType.AND:
            covered_in_this_branch = set()
            for child in node.children:
                child_covered = evaluate_tree_completeness(child)
                if not child_covered:
                    return None
                covered_in_this_branch.update(child_covered)
            return covered_in_this_branch

        elif node.node_type == NodeType.XOR:
            valid_branches = []
            for child in node.children:
                child_covered = evaluate_tree_completeness(child)
                if child_covered:
                    valid_branches.append(child_covered)

            if len(valid_branches) == 1:
                return valid_branches[0]
            elif len(valid_branches) > 1:
                return None
            else:
                return None

    actual_covered_ids = evaluate_tree_completeness(root)

    if actual_covered_ids is None:
        return False, "Completeness Violation: The scenario misses required paths or fails an AND/XOR condition."

    if actual_covered_ids != leaf_ids:
        return False, "Extraneous Leaves: The scenario contains leaves outside the required valid path."

    return True, "Valid: All paths explored and no constraints violated."
