# Bai 2: tim hai chi so co tong bang target
def solve(nums, target):
    # luu lai vi tri cac so da gap
    seen = {}

    for idx in range(len(nums)):
        need = target - nums[idx]      # so con thieu

        if need in seen:
            return seen[need], idx

        seen[nums[idx]] = idx

    return -1, -1


size, target = map(int, input().split())
nums = list(map(int, input().split()))
left, right = solve(nums, target)
print(left, right)
