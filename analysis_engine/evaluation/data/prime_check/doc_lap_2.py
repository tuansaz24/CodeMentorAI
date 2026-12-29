n = int(input())
so_uoc = 0
i = 1
while i * i <= n:
    if n % i == 0:
        so_uoc += 1
        if i != n // i:
            so_uoc += 1
    i += 1
if so_uoc == 2:
    print("YES")
else:
    print("NO")
