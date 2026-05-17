from collections import deque
from graph_builder import Graph


class LayoutEngine:
    NODE_W = 250
    NODE_H = 110
    V_GAP = 180
    H_GAP = 30
    MARGIN = 40

    def __init__(self, graph: Graph):
        self.graph = graph
        self.canvas_width: float = 800
        self.canvas_height: float = 600

    def layout(self):
        if not self.graph.nodes:
            return

        children: dict[str, list[str]] = {}
        parents: dict[str, list[str]] = {}
        for nid in self.graph.nodes:
            children[nid] = []
            parents[nid] = []

        for edge in self.graph.edges:
            if edge.from_id in children and edge.to_id in children:
                children[edge.from_id].append(edge.to_id)
                parents[edge.to_id].append(edge.from_id)

        roots = [nid for nid in self.graph.nodes if not parents[nid]]

        depth: dict[str, int] = {}
        queue: deque[str] = deque(roots)
        for r in roots:
            depth[r] = 0

        while queue:
            current = queue.popleft()
            for child in children.get(current, []):
                if child not in depth:
                    depth[child] = depth[current] + 1
                    queue.append(child)

        orphans = [nid for nid in self.graph.nodes if nid not in depth]
        max_d = max(depth.values()) if depth else 0
        for nid in orphans:
            max_d += 1
            depth[nid] = max_d

        depth_nodes: dict[int, list[str]] = {}
        for nid, d in depth.items():
            depth_nodes.setdefault(d, []).append(nid)

        max_depth = max(depth_nodes.keys())

        for i in range(3):
            self._assign_x(depth_nodes, parents, children, max_depth)

        self._pull_children(children, parents)
        self._prevent_overlaps()
        self._compute_bounds()

    def _pull_children(self, children: dict[str, list[str]],
                       parents: dict[str, list[str]]):
        """Pull distant children closer to their parent"""
        for pid, cids in children.items():
            if not cids:
                continue
            p_node = self.graph.nodes[pid]
            for cid in cids:
                c_node = self.graph.nodes[cid]
                dist = abs(c_node.x - p_node.x)
                if dist > self.NODE_W * 3:
                    # Pull halfway toward parent
                    mid = (c_node.x + p_node.x) / 2
                    c_node.x = mid

    def _prevent_overlaps(self):
        for _ in range(3):
            moved = False
            nodes = sorted(self.graph.nodes.values(), key=lambda n: (n.y, n.x))
            for i, a in enumerate(nodes):
                for j in range(i + 1, len(nodes)):
                    b = nodes[j]
                    if b.y >= a.y + self.NODE_H:
                        break
                    if abs(b.y - a.y) < self.NODE_H and abs(b.x - a.x) < self.NODE_W:
                        b.x = a.x + self.NODE_W + self.H_GAP
                        moved = True
            if not moved:
                break

    def _assign_x(self, depth_nodes: dict[int, list[str]],
                  parents: dict[str, list[str]],
                  children: dict[str, list[str]],
                  max_depth: int):
        positions: dict[str, float] = {}
        for nid in self.graph.nodes:
            positions[nid] = self.graph.nodes[nid].x

        for d in range(max_depth + 1):
            node_ids = depth_nodes[d]

            if d == 0:
                node_ids.sort(key=lambda nid: positions.get(nid, 0))
            else:
                node_ids.sort(key=lambda nid: self._upstream_x(nid, parents, positions))

            next_x = self.MARGIN
            new_x: dict[str, float] = {}

            for nid in node_ids:
                target = next_x
                p_x = self._upstream_x(nid, parents, positions)
                if p_x is not None:
                    target = p_x
                x = max(next_x, target - self.H_GAP * 2)
                new_x[nid] = x
                next_x = x + self.NODE_W + self.H_GAP

            for nid, x in new_x.items():
                self.graph.nodes[nid].x = x
                self.graph.nodes[nid].y = self.MARGIN + d * self.V_GAP

        for d in range(max_depth - 1, -1, -1):
            node_ids = depth_nodes[d]
            for nid in node_ids:
                ch = children.get(nid, [])
                if not ch:
                    continue
                ch_cx = sum(self.graph.nodes[c].x + self.NODE_W / 2 for c in ch) / len(ch)
                ideal = ch_cx - self.NODE_W / 2
                self.graph.nodes[nid].x = ideal

        self._resolve_overlaps(depth_nodes, max_depth)

    def _upstream_x(self, nid: str, parents: dict[str, list[str]],
                    positions: dict[str, float]) -> float | None:
        p_ids = parents.get(nid, [])
        if not p_ids:
            return None
        return sum(positions.get(p, 0) for p in p_ids) / len(p_ids)

    def _resolve_overlaps(self, depth_nodes: dict[int, list[str]], max_depth: int):
        for d in range(max_depth + 1):
            node_ids = sorted(depth_nodes[d], key=lambda n: self.graph.nodes[n].x)
            next_x = self.MARGIN
            for nid in node_ids:
                node = self.graph.nodes[nid]
                if node.x < next_x:
                    node.x = next_x
                next_x = node.x + self.NODE_W + self.H_GAP

    def _compute_bounds(self):
        max_x = max(n.x for n in self.graph.nodes.values()) + self.NODE_W + self.MARGIN
        max_y = max(n.y for n in self.graph.nodes.values()) + self.NODE_H + self.MARGIN
        self.canvas_width = max(800, max_x)
        self.canvas_height = max(600, max_y)
