def tim_cap(a, k):
    vi_tri = {}
    ket_qua = (-1, -1)
    for i in range(len(a)):
        x = a[i]
        if k - x not in vi_tri:
            vi_tri[x] = i
        else:
            ket_qua = (vi_tri[k - x], i)
            break
    return ket_qua


n, k = map(int, input().split())
a = list(map(int, input().split()))
kq = tim_cap(a, k)
print(kq[0], kq[1])
