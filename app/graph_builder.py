from dataclasses import dataclass
from map_parser import MapParser, Trigger


@dataclass
class GraphNode:
    trigger: Trigger
    x: float = 0
    y: float = 0
    layer: int = 0


@dataclass
class GraphEdge:
    from_id: str
    to_id: str
    edge_type: str = 'enable'


class Graph:
    def __init__(self):
        self.nodes: dict[str, GraphNode] = {}
        self.edges: list[GraphEdge] = []

    def build(self, parser: MapParser):
        self.nodes.clear()
        self.edges.clear()

        for trig_id, trigger in parser.triggers.items():
            if self._is_placeholder(trigger):
                continue
            self.nodes[trig_id] = GraphNode(trigger=trigger)

        for trig_id, trigger in parser.triggers.items():
            if trig_id not in self.nodes:
                continue
            for action in trigger.actions:
                if action.action_type == 53:
                    if len(action.params) >= 2 and action.params[1] in self.nodes:
                        self.edges.append(GraphEdge(
                            from_id=trig_id, to_id=action.params[1]
                        ))

    def _is_placeholder(self, trigger) -> bool:
        if not trigger.events:
            return True
        return all(e.event_type == 0 for e in trigger.events)
