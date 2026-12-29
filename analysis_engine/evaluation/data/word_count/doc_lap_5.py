tu = sorted(input().lower().split())
tot_nhat, dem_max = tu[0], 1
dang_dem = 1
for i in range(1, len(tu)):
    if tu[i] == tu[i - 1]:
        dang_dem += 1
    else:
        dang_dem = 1
    if dang_dem > dem_max:
        dem_max = dang_dem
        tot_nhat = tu[i]
print(tot_nhat, dem_max)
