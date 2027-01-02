from typing import Literal

from pydantic import BaseModel

from systemcraft.domain.architecture import ArchitectureGraph

# Data stores only receive traffic; they never call other components.
# Example of a violation: postgresql -> compute
TERMINAL_TYPES = {"postgresql", "nosql_db", "redis_cache"}
QUEUE_TYPE = "message_queue"


# One problem found in a graph. "error" blocks evaluation and saving a revision;
# "warning" is shown to the user but does not block anything.
# path points at the exact spot in the JSON (e.g. "edges[2].flow_type"), and
# node_id / edge_id let the UI highlight the offending element on the canvas.
class Issue(BaseModel):
    severity: Literal["error", "warning"]
    code: str
    message: str
    path: str
    node_id: str | None = None
    edge_id: str | None = None


def has_errors(issues: list[Issue]) -> bool:
    return any(i.severity == "error" for i in issues)


# Depth-first search that returns the first cycle found, or None.
# Scenario: a -> b -> c -> a  returns ["a", "b", "c", "a"].
# Colors: white = not visited yet, grey = on the path we are currently walking,
# black = fully explored. Reaching a grey node means we looped back onto our own
# path, which is a cycle.
def _find_cycle(adjacency: dict[str, list[str]]) -> list[str] | None:
    white, grey, black = 0, 1, 2
    color = dict.fromkeys(adjacency, white)
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        color[node] = grey
        stack.append(node)
        for nxt in adjacency[node]:
            if color[nxt] == grey:
                return stack[stack.index(nxt) :] + [nxt]
            if color[nxt] == white:
                found = visit(nxt)
                if found:
                    return found
        color[node] = black
        stack.pop()
        return None

    for start in adjacency:
        if color[start] == white:
            found = visit(start)
            if found:
                return found
    return None


def validate_graph(graph: ArchitectureGraph) -> list[Issue]:
    issues: list[Issue] = []

    def add(severity, code, message, path, node_id=None, edge_id=None):
        issues.append(
            Issue(
                severity=severity,
                code=code,
                message=message,
                path=path,
                node_id=node_id,
                edge_id=edge_id,
            )
        )

    # Scenario: a brand new architecture with no components on the canvas.
    # Allowed as a draft, but there is nothing to evaluate.
    if not graph.nodes:
        add("error", "empty_graph", "Add at least one component to evaluate.", "nodes")

    # Scenario: two nodes share the same id, e.g. two nodes both named "app-1".
    # Only the first is kept so later edge checks have one node per id.
    nodes = {}
    for i, node in enumerate(graph.nodes):
        if node.id in nodes:
            add(
                "error",
                "duplicate_node_id",
                f"Node id '{node.id}' is used more than once.",
                f"nodes[{i}].id",
                node_id=node.id,
            )
        else:
            nodes[node.id] = node

    adjacency: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    connected: set[str] = set()
    edge_ids: set[str] = set()
    pairs: set[tuple[str, str]] = set()

    for i, edge in enumerate(graph.edges):
        path = f"edges[{i}]"

        # Scenario: two edges share the same id, e.g. both called "e1".
        if edge.id in edge_ids:
            add(
                "error",
                "duplicate_edge_id",
                f"Edge id '{edge.id}' is used more than once.",
                f"{path}.id",
                edge_id=edge.id,
            )
        edge_ids.add(edge.id)

        # Scenario: an edge points at a node that does not exist, e.g. the node was
        # deleted but its edge was left behind, or an AI-generated graph used a
        # wrong id. Reported once per missing end.
        source, target = nodes.get(edge.source), nodes.get(edge.target)
        if source is None:
            add(
                "error",
                "unknown_source",
                f"Edge '{edge.id}' starts at unknown node '{edge.source}'.",
                f"{path}.source",
                edge_id=edge.id,
            )
        if target is None:
            add(
                "error",
                "unknown_target",
                f"Edge '{edge.id}' ends at unknown node '{edge.target}'.",
                f"{path}.target",
                edge_id=edge.id,
            )
        # A broken edge cannot be checked further (there is no node to inspect),
        # so skip the remaining rules for it and avoid noisy follow-up errors.
        if source is None or target is None:
            continue

        # Scenario: a node connected to itself, e.g. app-1 -> app-1.
        if edge.source == edge.target:
            add(
                "error",
                "self_loop",
                f"Edge '{edge.id}' connects '{edge.source}' to itself.",
                path,
                edge_id=edge.id,
            )
            continue

        # Scenario: the same two nodes connected twice, e.g. two separate edges
        # both going gateway -> app. Traffic would be counted twice.
        if (edge.source, edge.target) in pairs:
            add(
                "error",
                "duplicate_edge",
                f"'{edge.source}' is already connected to '{edge.target}'.",
                path,
                edge_id=edge.id,
            )
        pairs.add((edge.source, edge.target))

        connected.update((edge.source, edge.target))
        adjacency[edge.source].append(edge.target)

        # Scenario: a data store sends traffic onward, e.g. postgresql -> compute.
        # In this model databases and caches are endpoints, not callers.
        if source.type in TERMINAL_TYPES:
            add(
                "error",
                "terminal_has_outgoing",
                f"'{source.id}' ({source.type}) is a data store and cannot send traffic onward.",
                path,
                node_id=source.id,
                edge_id=edge.id,
            )
        # Scenario: an edge to or from a message queue that is marked "sync",
        # e.g. app -> queue with flow_type "sync". Queue traffic is asynchronous
        # by definition: the sender does not wait for the consumer.
        touches_queue = QUEUE_TYPE in (source.type, target.type)
        if touches_queue and edge.flow_type != "async":
            add(
                "error",
                "queue_edge_must_be_async",
                f"Edge '{edge.id}' touches a message queue, so it must be async.",
                f"{path}.flow_type",
                edge_id=edge.id,
            )
        # Scenario: an async edge with no queue at either end, e.g. app -> db
        # marked "async". In this model async processing always goes through a queue.
        if edge.flow_type == "async" and not touches_queue:
            add(
                "error",
                "async_requires_queue",
                f"Async edge '{edge.id}' must connect to or from a message queue.",
                f"{path}.flow_type",
                edge_id=edge.id,
            )

    # Scenario: traffic can loop forever, e.g. a -> b -> c -> a. Cycles are not
    # supported by the evaluation engine, so they are rejected instead of
    # producing misleading numbers.
    cycle = _find_cycle(adjacency)
    if cycle:
        add(
            "error",
            "cycle",
            "Cycle detected: " + " -> ".join(cycle),
            "edges",
            node_id=cycle[0],
        )

    # Scenario (warning): a component with no edges at all, e.g. a serverless
    # function dropped on the canvas but never connected. Only meaningful when
    # there is more than one node; a single node is just a work in progress.
    if len(nodes) > 1:
        for node_id in nodes:
            if node_id not in connected:
                add(
                    "warning",
                    "orphan_node",
                    f"'{node_id}' is not connected to anything.",
                    "nodes",
                    node_id=node_id,
                )

    has_cache = any(n.type == "redis_cache" for n in graph.nodes)
    ratio = graph.workload.cache_hit_ratio

    # Scenario (warning): cache_hit_ratio is 70 but there is no Redis node.
    # The ratio would silently do nothing, so tell the user.
    if ratio > 0 and not has_cache:
        add(
            "warning",
            "cache_hit_ratio_ignored",
            "A cache hit ratio is set but the architecture has no cache, so it will be ignored.",
            "workload.cache_hit_ratio",
        )
    # Scenario (warning): a Redis node exists but cache_hit_ratio is 0, so the
    # cache would absorb no reads and add cost without any benefit.
    if has_cache and ratio == 0:
        add(
            "warning",
            "cache_without_hit_ratio",
            "The architecture has a cache but the cache hit ratio is 0%.",
            "workload.cache_hit_ratio",
        )

    return issues
