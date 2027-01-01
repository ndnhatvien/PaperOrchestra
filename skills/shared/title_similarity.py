"""Normalized Indel similarity (insert/delete edit distance, score 0–100)."""
def ratio(a: str, b: str) -> int:
    if not a and not b:
        return 100
    # Indel distance = |a|+|b|-2*longest common subsequence.
    if len(a) < len(b):
        a, b = b, a
    dp = [0] * (len(b) + 1)
    for x in a:
        diagonal = 0
        for j, y in enumerate(b, 1):
            old = dp[j]
            dp[j] = diagonal + 1 if x == y else max(dp[j], dp[j-1])
            diagonal = old
    return round(200 * dp[-1] / (len(a) + len(b)))
