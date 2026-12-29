from collections import Counter

dem = Counter(input().lower().split())
tu, so = min(dem.items(), key=lambda cap: (-cap[1], cap[0]))
print(tu, so)
