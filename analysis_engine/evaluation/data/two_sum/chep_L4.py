def so_con_thieu(tong, x):
    return tong - x


def tim(ds, tong):
    da_gap = {}
    for vt in range(len(ds)):
        thieu = so_con_thieu(tong, ds[vt])
        if thieu in da_gap:
            return da_gap[thieu], vt
        da_gap[ds[vt]] = vt
    return -1, -1


def main():
    n, tong = map(int, input().split())
    ds = list(map(int, input().split()))
    p, q = tim(ds, tong)
    print(p, q)


main()
