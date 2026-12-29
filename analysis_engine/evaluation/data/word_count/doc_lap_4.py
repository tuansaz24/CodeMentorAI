dem = {}
for tu in input().lower().split():
    dem[tu] = dem.get(tu, 0) + 1
nhieu = max(dem.values())
for tu in sorted(dem):
    if dem[tu] == nhieu:
        print(tu, nhieu)
        break
