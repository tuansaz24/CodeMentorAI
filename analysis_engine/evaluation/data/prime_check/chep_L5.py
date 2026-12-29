def la_nguyen_to(n):
    if n <= 1:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


n = int(input())
print("YES" if la_nguyen_to(n) else "NO")
