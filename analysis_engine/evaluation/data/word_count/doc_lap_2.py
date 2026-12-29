words = input().lower().split()
answer = None
for w in set(words):
    c = words.count(w)
    if answer is None or c > answer[1] or (c == answer[1] and w < answer[0]):
        answer = (w, c)
print(answer[0], answer[1])
