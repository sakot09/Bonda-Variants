import itertools
import string
from collections import Counter


def consistent_rankings(relations, teams):
    valid = []
    for perm in itertools.permutations(teams):
        position = {team: i for i, team in enumerate(perm)}
        if all(position[winner] < position[loser] for winner, loser in relations):
            valid.append(perm)
    return valid


def transitive_closure(edges, teams):
    closure = set(edges)
    changed = True
    while changed:
        changed = False
        for a in teams:
            for b in teams:
                if (a, b) not in closure:
                    continue
                for c in teams:
                    if (b, c) in closure and (a, c) not in closure:
                        closure.add((a, c))
                        changed = True
    return closure


def is_acyclic(closure):
    return not any((b, a) in closure for a, b in closure)


def all_partial_orders(teams):
    pairs = list(itertools.combinations(teams, 2))
    posets = {}
    for choices in itertools.product(range(3), repeat=len(pairs)):
        edges = set()
        for (x, y), choice in zip(pairs, choices):
            if choice == 1:
                edges.add((x, y))
            elif choice == 2:
                edges.add((y, x))
        closure = transitive_closure(edges, teams)
        if not is_acyclic(closure):
            continue
        key = frozenset(closure)
        if key not in posets:
            posets[key] = consistent_rankings(closure, teams)
    return posets


if __name__ == "__main__":
    teams = string.ascii_uppercase[:4]
    posets = all_partial_orders(teams)

    counts = Counter(len(rankings) for rankings in posets.values())
    print(f"{len(posets)} distinct partial orders on {teams}")
    print("distribution of how many final rankings each one allows:")
    for num_rankings in sorted(counts):
        print(f"  {num_rankings:2d} possible ranking(s): {counts[num_rankings]} partial order(s)")
    print()

    print("example partial order for each case:")
    seen = set()
    for edges, rankings in sorted(posets.items(), key=lambda kv: len(kv[1])):
        n = len(rankings)
        if n in seen:
            continue
        seen.add(n)
        known = sorted(f"{a}>{b}" for a, b in edges)
        print(f"\n{n} ranking(s) possible from knowing: {', '.join(known) if known else '(nothing)'}")
        for ranking in rankings:
            print("   " + " > ".join(ranking))
