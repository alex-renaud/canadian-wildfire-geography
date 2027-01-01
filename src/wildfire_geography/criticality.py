"""Scenario-only corridor criticality for small directed case-study graphs."""
import networkx as nx


def reachable(graph, origin, destinations):
    if origin not in graph:
        return set()
    return (nx.descendants(graph, origin) | {origin}) & set(destinations)


def closure_impact(graph, origin, destinations, corridors):
    """Remove all arcs belonging to a physical corridor, preserving parallel arcs."""
    baseline = reachable(graph, origin, destinations)
    result = {}
    for corridor, edges in corridors.items():
        disrupted = graph.copy()
        disrupted.remove_edges_from(edges)
        result[corridor] = len(baseline - reachable(disrupted, origin, destinations))
    return result


def capacity_bound(graph, origin, destination):
    """Static vehicles/hour upper bound; no travel time or congestion model."""
    if graph.is_multigraph():
        raise ValueError('aggregate parallel arc capacities explicitly')
    for _, _, attrs in graph.edges(data=True):
        if 'capacity' not in attrs or not 0 <= attrs['capacity'] < float('inf'):
            raise ValueError('finite nonnegative capacity required')
    return nx.maximum_flow_value(graph, origin, destination)
