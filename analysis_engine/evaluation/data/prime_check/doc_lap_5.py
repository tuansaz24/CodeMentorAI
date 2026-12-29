def sang(gioi_han):
    danh_dau = [True] * (gioi_han + 1)
    ds = []
    for p in range(2, gioi_han + 1):
        if danh_dau[p]:
            ds.append(p)
            for boi in range(p * p, gioi_han + 1, p):
                danh_dau[boi] = False
    return ds


n = int(input())
kq = "YES" if n >= 2 else "NO"
for p in sang(int(n ** 0.5) + 1):
    if p < n and n % p == 0:
        kq = "NO"
print(kq)
