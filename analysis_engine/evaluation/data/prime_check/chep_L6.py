import math


def la_nguyen_to(n):
    kq = n >= 2
    i = 2
    can = math.sqrt(n)
    while kq and i <= can:
        if n % i == 0:
            kq = False
        i = i + 1
    return kq


n = int(input())
if not la_nguyen_to(n):
    print("NO")
else:
    print("YES")
