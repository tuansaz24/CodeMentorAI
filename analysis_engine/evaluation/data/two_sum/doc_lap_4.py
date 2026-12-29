n, target = map(int, input().split())
nums = [int(x) for x in input().split()]
seen = dict()
for idx, val in enumerate(nums):
    if target - val in seen:
        print(seen[target - val], idx)
        break
    seen[val] = idx
