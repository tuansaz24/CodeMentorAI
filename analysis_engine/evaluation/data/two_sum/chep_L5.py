def tim_cap(a, k):
    bang = dict()
    i = 0
    while i < len(a):
        can = k - a[i]
        if bang.get(can) is not None:
            return bang[can], i
        bang[a[i]] = i
        i += 1
    return -1, -1


n, k = map(int, input().split())
a = [int(x) for x in input().split()]
i, j = tim_cap(a, k)
print(i, j)
