import argparse
import csv
import itertools
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path

TEAMS = 'ABCD'
GAME_TYPES = tuple(itertools.permutations(TEAMS, 2))
RELABELINGS = tuple(dict(zip(TEAMS, p)) for p in itertools.permutations(TEAMS))


def canonical_games(games):
    return min(tuple(sorted((p[w], p[l]) for w, l in games)) for p in RELABELINGS)


def solve_exact(matrix, rhs):
    rows = [[Fraction(x) for x in row] + [Fraction(b)]
            for row, b in zip(matrix, rhs)]
    for col in range(len(rows)):
        pivot = next(i for i in range(col, len(rows)) if rows[i][col])
        rows[col], rows[pivot] = rows[pivot], rows[col]
        divisor = rows[col][col]
        rows[col] = [x / divisor for x in rows[col]]
        for i in range(len(rows)):
            if i != col:
                factor = rows[i][col]
                rows[i] = [a - factor * b for a, b in zip(rows[i], rows[col])]
    return tuple(row[-1] for row in rows)


def ranking(scores):
    return tuple(tuple(t for t, s in zip(TEAMS, scores) if s == v)
                 for v in sorted(set(scores), reverse=True))


def format_ranking(groups):
    return ' > '.join(' = '.join(g) for g in groups)


def analyze(games):
    matrix = [[2 * (i == j) for j in range(4)] for i in range(4)]
    wins, losses = [0] * 4, [0] * 4
    for winner, loser in games:
        i, j = TEAMS.index(winner), TEAMS.index(loser)
        if i == j:
            raise ValueError('A candidate cannot play itself')
        wins[i] += 1
        losses[j] += 1
        matrix[i][i] += 1
        matrix[j][j] += 1
        matrix[i][j] -= 1
        matrix[j][i] -= 1
    net = tuple(w - l for w, l in zip(wins, losses))
    rhs = tuple(1 + Fraction(v, 2) for v in net)
    scores = solve_exact(matrix, rhs)
    reversals, splits = [], []
    for i, j in itertools.combinations(range(4), 2):
        if (net[i] - net[j]) * (scores[i] - scores[j]) < 0:
            reversals.append(TEAMS[i] + TEAMS[j])
        if net[i] == net[j] and scores[i] != scores[j]:
            splits.append(TEAMS[i] + TEAMS[j])
    return dict(matrix=matrix, rhs=rhs, wins=wins, losses=losses, net=net,
                scores=scores, colley_rank=ranking(scores), net_rank=ranking(net),
                reversals=reversals, splits=splits)


def enumerate_cases(num_games):
    orbits = Counter(canonical_games(games) for games in
                     itertools.combinations_with_replacement(GAME_TYPES, num_games))
    return [(games, count, analyze(games)) for games, count in sorted(orbits.items())]


def game_text(games):
    return ', '.join(f'{w} > {l}' for w, l in sorted(games))


def compare_balanced_wins(num_games, copies):
    counts = Counter()
    example = None
    best_example = 0
    for games, _, before in enumerate_cases(num_games):
        for a, b in itertools.combinations(TEAMS, 2):
            added = ((a, b), (b, a)) * copies
            after = analyze(games + added)
            counts['comparisons'] += 1
            counts['scores'] += before['scores'] != after['scores']
            if before['colley_rank'] == after['colley_rank']:
                continue
            counts['rankings'] += 1
            old_top, new_top = before['colley_rank'][0], after['colley_rank'][0]
            top_changed = old_top != new_top
            winner_changed = top_changed and len(old_top) == len(new_top) == 1
            counts['top_groups'] += top_changed
            counts['unique_winners'] += winner_changed
            priority = 1 + top_changed + winner_changed
            if priority > best_example:
                example = (games, (a, b), before, after)
                best_example = priority
    return counts, example


def print_balanced_win_results(sizes, copies):
    print(f'Adding {copies} win(s) in each direction for one pair at a time')
    for size in sizes:
        counts, example = compare_balanced_wins(size, copies)
        print(f"\n{size} starting games, {counts['comparisons']} comparisons")
        print(f"  Scores changed: {counts['scores']}")
        print(f"  Rankings changed: {counts['rankings']}")
        print(f"  First-place groups changed: {counts['top_groups']}")
        print(f"  One outright winner replaced by another: {counts['unique_winners']}")
        if example:
            games, (a, b), before, after = example
            print(f'  Start: {game_text(games)}')
            print(f'  Add: {copies} × ({a} > {b}, {b} > {a})')
            for label, result in [('Before', before), ('After', after)]:
                scores = ', '.join(f'{team}={score}' for team, score in zip(TEAMS, result['scores']))
                print(f"  {label}: {format_ranking(result['colley_rank'])} ({scores})")


def case_details(case_id, games, result):
    lines = [f'{case_id}) {game_text(games)}', '']
    for i, row in enumerate(result['matrix']):
        lines.append(('C = ' if i == 0 else '    ')
                     + '[ ' + ' '.join(f'{value:>3}' for value in row) + ' ]')
    lines += ['v = (' + ', '.join(map(str, result['rhs'])) + ')',
              'r = (' + ', '.join(map(str, result['scores'])) + ')',
              format_ranking(result['colley_rank']), '', '']
    return lines


def write_results(output_dir, sizes):
    output_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for g in sizes:
        cases = enumerate_cases(g)
        assert sum(count for _, count, _ in cases) == math.comb(11 + g, g)
        details = [f'{g} games', '']
        with (output_dir / f'{g}_games.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Case', 'Games', 'Matrix', 'Right-hand side',
                             'Colley A', 'Colley B', 'Colley C', 'Colley D', 'Ranking'])
            for i, (games, _, result) in enumerate(cases, 1):
                case_id = f'{g}.{i}'
                writer.writerow([case_id, game_text(games), repr(result['matrix']),
                                 ', '.join(map(str, result['rhs'])),
                                 *map(str, result['scores']),
                                 format_ranking(result['colley_rank'])])
                details.extend(case_details(case_id, games, result))
        (output_dir / f'{g}_games.txt').write_text('\n'.join(details) + '\n')
        report.extend(details)
    (output_dir / 'sanay_results.txt').write_text('\n'.join(report) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Enumerate four-candidate Colley game outcomes.')
    parser.add_argument('--games', nargs='+', type=int, choices=(2, 3, 4), default=[2, 3, 4])
    parser.add_argument('--output-dir', type=Path, default=Path('results/sanay_games'))
    parser.add_argument('--balanced-wins', type=int, metavar='COPIES',
                        help='Compare rankings after adding COPIES wins each way for each pair in turn.')
    args = parser.parse_args()
    sizes = sorted(set(args.games))
    if args.balanced_wins is not None:
        if args.balanced_wins < 1:
            parser.error('--balanced-wins must be at least 1')
        print_balanced_win_results(sizes, args.balanced_wins)
    else:
        lines = write_results(args.output_dir, sizes)
        for line in lines:
            if line in ('2 games', '3 games', '4 games'):
                print(line)
        print(f'Full results: {args.output_dir / "sanay_results.txt"}')
