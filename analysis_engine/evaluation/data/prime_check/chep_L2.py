import math

# Ham kiem tra so nguyen to
def check(x):
    """Tra ve True neu x la so nguyen to."""
    if x < 2: return False
    for uoc in range(2, int(math.sqrt(x)) + 1):
        if x % uoc == 0: return False
    return True

so = int(input())   # nhap so
if check(so): print("YES")
else: print("NO")
