def tim_hai_so(day, tong):
    nho = {}
    dem = 0
    do_dai = len(day)
    for t in range(do_dai):
        dem = dem + 1
        con_lai = tong - day[t]
        if con_lai in nho:
            return nho[con_lai], t
        nho[day[t]] = t
    return None, None


n, tong = map(int, input().split())
day = list(map(int, input().split()))
x, y = tim_hai_so(day, tong)
print(x, y)
