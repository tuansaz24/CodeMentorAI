cau = input().lower()
tan_suat = {}
for tu in cau.split():
    if tu in tan_suat:
        tan_suat[tu] += 1
    else:
        tan_suat[tu] = 1
tu_nhieu = ""
lon_nhat = 0
for tu in sorted(tan_suat):
    if tan_suat[tu] > lon_nhat:
        lon_nhat = tan_suat[tu]
        tu_nhieu = tu
print(tu_nhieu, lon_nhat)
