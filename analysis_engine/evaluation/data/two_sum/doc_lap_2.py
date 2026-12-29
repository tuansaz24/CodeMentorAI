n, target = map(int, input().split())
nums = list(map(int, input().split()))
order = sorted(range(n), key=lambda i: nums[i])
lo, hi = 0, n - 1
while lo < hi:
    total = nums[order[lo]] + nums[order[hi]]
    if total == target:
        break
    if total < target:
        lo += 1
    else:
        hi -= 1
first, second = order[lo], order[hi]
print(min(first, second), max(first, second))
