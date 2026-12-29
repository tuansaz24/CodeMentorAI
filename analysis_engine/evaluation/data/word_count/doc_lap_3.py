from collections import defaultdict

counts = defaultdict(int)
for token in input().lower().split():
    counts[token] += 1
ranking = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
print(*ranking[0])
