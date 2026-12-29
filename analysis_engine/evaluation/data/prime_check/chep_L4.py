import math


def chia_het(a, b):
    return a % b == 0


def nguyen_to(m):
    if m < 2:
        return False
    for k in range(2, int(math.sqrt(m)) + 1):
        if chia_het(m, k):
            return False
    return True


def in_ket_qua(dung):
    if dung:
        print("YES")
    else:
        print("NO")


m = int(input())
in_ket_qua(nguyen_to(m))
