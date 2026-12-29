cau = input().lower()
tan_suat = {}
tu_nhieu = ""
lon_nhat = 0
for tu in cau.split():
    if tu in tan_suat:
        tan_suat[tu] += 1
    else:
        tan_suat[tu] = 1
    if tan_suat[tu] > lon_nhat:
        lon_nhat = tan_suat[tu]
        tu_nhieu = tu
    elif tan_suat[tu] == lon_nhat and tu < tu_nhieu:
        tu_nhieu = tu
print(tu_nhieu, lon_nhat)
