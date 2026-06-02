import itertools
from enum import Enum, auto
from typing import List, Optional


class NodeType(Enum):
    AND = auto()
    XOR = auto()


class Aspect:
    def __init__(self, name: str):
        self.name = name


class Subject(Aspect): pass


class Feature(Aspect): pass


class Approach(Aspect): pass


class Action:
    id_iter = itertools.count(1)

    def __init__(self, name: str, node_type: NodeType = NodeType.AND, aspect: Optional[Aspect] = None):
        self.id = next(self.id_iter)
        self.name = name
        self.node_type = node_type
        self.children: List[Action] = []
        self.parent: Optional[Action] = None
        self.depth: int = 0

        self.subjects = [aspect] if isinstance(aspect, Subject) else []
        self.approaches = [aspect] if isinstance(aspect, Approach) else []
        self.features = [aspect] if isinstance(aspect, Feature) else []

    def add_children(self, *args: 'Action') -> 'Action':
        for child in args:
            child.parent = self
            child.depth = self.depth + 1

        self.children.extend(args)
        return self

    def __repr__(self):
        return f'<Action ID={self.id} Name="{self.name}" depth={self.depth}>'


class Alternative:
    def __init__(self, selected_action: Action, available_actions: List[Action]):
        self.scenario_selects = selected_action
        self.can_choose_from = available_actions


class Scenario:
    def __init__(self):
        self.alternatives: List[Alternative] = []
