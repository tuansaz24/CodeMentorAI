def tim_cap(a, k):
    vi_tri = {}
    for i in range(len(a)):
        can = k - a[i]
        if can in vi_tri:
            return vi_tri[can], i
        vi_tri[a[i]] = i
    return -1, -1


n, k = map(int, input().split())
a = list(map(int, input().split()))
i, j = tim_cap(a, k)
print(i, j)
