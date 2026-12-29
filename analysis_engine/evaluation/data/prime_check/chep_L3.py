import math


def kiem_tra(so):
    nho_nhat = 2
    if so < nho_nhat:
        return False
    can_bac_hai = int(math.sqrt(so))
    for d in range(nho_nhat, can_bac_hai + 1):
        if so % d == 0:
            return False
    return True


gia_tri = int(input())
ket_qua = kiem_tra(gia_tri)
if ket_qua:
    print("YES")
else:
    print("NO")
