n, k = map(int, input().split())
a = list(map(int, input().split()))
cuoi = {x: i for i, x in enumerate(a)}
for i, x in enumerate(a):
    j = cuoi.get(k - x, -1)
    if j > i:
        print(i, j)
        break
