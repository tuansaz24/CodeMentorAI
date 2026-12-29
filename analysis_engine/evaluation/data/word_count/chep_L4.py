def dem_tu(cau):
    tan_suat = {}
    for tu in cau.split():
        if tu in tan_suat:
            tan_suat[tu] += 1
        else:
            tan_suat[tu] = 1
    return tan_suat


def nhieu_nhat(tan_suat):
    tu_nhieu = ""
    lon_nhat = 0
    for tu in sorted(tan_suat):
        if tan_suat[tu] > lon_nhat:
            lon_nhat = tan_suat[tu]
            tu_nhieu = tu
    return tu_nhieu, lon_nhat


ket_qua = nhieu_nhat(dem_tu(input().lower()))
print(ket_qua[0], ket_qua[1])
