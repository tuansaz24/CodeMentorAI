# doc cau va chuyen ve chu thuong
line = input().lower()

freq = {}
for word in line.split():
    if word in freq:
        freq[word] += 1
    else:
        freq[word] = 1

# tim tu xuat hien nhieu nhat
best = ""
best_count = 0
for word in sorted(freq):
    if freq[word] > best_count:
        best_count = freq[word]
        best = word

print(best, best_count)
