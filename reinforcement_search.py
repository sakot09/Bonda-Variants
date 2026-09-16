import random
from main import getCombinations, numCombinations, get_ranking
from colley_matrix import colley_matrix, win_loss, b_values, borda_colley_scores, colley_ranking

CANDIDATES = 3
POOL_SIZE = 4000
MAX_COUNT = 6
PAIRS_PER_BUCKET = 4000


def random_profile(combos, max_count):
    counts = [random.randint(0, max_count) for _ in combos]
    while sum(counts) == 0:
        counts = [random.randint(0, max_count) for _ in combos]
    return dict(zip(combos, counts))


def merge_profiles(p1, p2):
    merged = dict(p1)
    for k, v in p2.items():
        merged[k] = merged.get(k, 0) + v
    return merged


MARGIN = 1e-3


def colley_winner_and_rank(profile, candidates):
    matrix = colley_matrix(profile, candidates)
    wl = win_loss(profile, candidates)
    b = b_values(wl, candidates)
    scores = borda_colley_scores(matrix, b)
    rank = colley_ranking(scores, candidates)
    sorted_scores = sorted(scores, reverse=True)
    margin = sorted_scores[0] - sorted_scores[1]
    return rank, margin


def winloss_rank(profile, candidates):
    import string
    wl = win_loss(profile, candidates)
    letters = string.ascii_uppercase[:candidates]
    scores = dict(zip(letters, wl))
    return get_ranking(scores)


def search(candidates, pool_size, max_count, pairs_per_bucket):
    combos = getCombinations(candidates)

    pool = []
    for _ in range(pool_size):
        profile = random_profile(combos, max_count)
        rank, margin = colley_winner_and_rank(profile, candidates)
        if margin < MARGIN:
            continue
        wl_rank = winloss_rank(profile, candidates)
        pool.append((profile, rank, wl_rank))

    buckets = {}
    for entry in pool:
        winner = entry[1][0]
        buckets.setdefault(winner, []).append(entry)

    attempts = 0
    for winner, entries in buckets.items():
        n = len(entries)
        if n < 2:
            continue
        tries = min(pairs_per_bucket, n * (n - 1) // 2)
        for _ in range(tries):
            i, j = random.sample(range(n), 2)
            p1, rank1, wl1 = entries[i]
            p2, rank2, wl2 = entries[j]
            attempts += 1

            merged = merge_profiles(p1, p2)
            merged_rank, merged_margin = colley_winner_and_rank(merged, candidates)
            if merged_margin < MARGIN:
                continue

            if merged_rank[0] != winner:
                colley_differs_from_wl = (rank1[0] != wl1[0]) or (rank2[0] != wl2[0])
                return {
                    "p1": p1, "p2": p2, "merged": merged,
                    "winner": winner, "merged_winner": merged_rank[0],
                    "rank1": rank1, "rank2": rank2, "merged_rank": merged_rank,
                    "wl1": wl1, "wl2": wl2,
                    "colley_differs_from_wl": colley_differs_from_wl,
                    "attempts": attempts,
                }

    return None


def search_until_found(candidates, pool_size, max_count, pairs_per_bucket, report_every=1):
    pass_num = 0
    total_attempts = 0
    while True:
        pass_num += 1
        result = search(candidates, pool_size, max_count, pairs_per_bucket)
        total_attempts += result["attempts"] if result else pool_size
        if result is not None:
            result["pass_num"] = pass_num
            result["total_attempts"] = total_attempts
            return result
        if pass_num % report_every == 0:
            print(f"pass {pass_num}: no counter-example yet ({total_attempts} total merge attempts so far)")


if __name__ == "__main__":
    result = search_until_found(CANDIDATES, POOL_SIZE, MAX_COUNT, PAIRS_PER_BUCKET)

    print("=== Reinforcement counter-example found ===")
    print(f"Found on pass {result['pass_num']} ({result['total_attempts']} total merge attempts)")
    print(f"\nProfile 1: {result['p1']}")
    print(f"Colley rank 1: {result['rank1']}  (win-loss rank: {result['wl1']})")
    print(f"\nProfile 2: {result['p2']}")
    print(f"Colley rank 2: {result['rank2']}  (win-loss rank: {result['wl2']})")
    print(f"\nCombined profile: {result['merged']}")
    print(f"Combined colley rank: {result['merged_rank']}")
    print(f"\nCommon winner in P1, P2: {result['winner']}")
    print(f"Winner after merging: {result['merged_winner']}")
    print(f"Colley ranking differs from win-loss ranking in at least one profile: {result['colley_differs_from_wl']}")
