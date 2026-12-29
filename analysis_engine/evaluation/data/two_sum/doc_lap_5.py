def main():
    n, k = [int(v) for v in input().split()]
    day = [int(v) for v in input().split()]
    for vt, so in enumerate(day):
        phan_sau = day[vt + 1:]
        if k - so in phan_sau:
            print(vt, vt + 1 + phan_sau.index(k - so))
            return


main()
