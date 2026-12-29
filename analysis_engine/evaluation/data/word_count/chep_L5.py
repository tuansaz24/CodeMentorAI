cau = input().lower()
cac_tu = cau.split()
bang = {}
i = 0
while i < len(cac_tu):
    tu = cac_tu[i]
    if tu not in bang:
        bang[tu] = 1
    else:
        bang[tu] = bang[tu] + 1
    i += 1
nhat = ""
so_lan = 0
for tu in sorted(bang):
    if bang[tu] > so_lan:
        so_lan = bang[tu]
        nhat = tu
print(nhat, so_lan)
