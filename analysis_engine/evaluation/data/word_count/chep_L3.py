s = input().lower()
max_dem = 0
max_tu = ""
tong_so_tu = 0
dem = {}
for w in s.split():
    tong_so_tu += 1
    if w in dem:
        dem[w] += 1
    else:
        dem[w] = 1
for w in sorted(dem):
    if dem[w] > max_dem:
        max_dem = dem[w]
        max_tu = w
print(max_tu, max_dem)
