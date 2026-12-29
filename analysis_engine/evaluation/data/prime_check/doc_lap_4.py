from math import isqrt

n = int(input())
prime = True
if n < 2:
    prime = False
elif n > 2 and n % 2 == 0:
    prime = False
else:
    for d in range(3, isqrt(n) + 1, 2):
        if n % d == 0:
            prime = False
            break
print("YES") if prime else print("NO")
