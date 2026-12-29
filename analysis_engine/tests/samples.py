"""Mã nguồn mẫu dùng chung cho các test."""

TINH_TONG = """\
def tinh_tong(arr):
    # cộng dồn phần tử
    tong = 0
    for x in arr:
        tong += x
    return tong
"""

SUM_LIST = """\
def sum_list(nums):
    res=0
    for item in nums:
        res+=item
    return res
"""

PRIME = {
    "python": """\
import sys

def la_nguyen_to(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True

def main():
    n = int(input())
    print("YES" if la_nguyen_to(n) else "NO")

if __name__ == "__main__":
    main()
""",
    "c": """\
#include <stdio.h>

int la_nguyen_to(long long n) {
    if (n < 2) return 0;
    for (long long i = 2; i * i <= n; i++) {
        if (n % i == 0) return 0;
    }
    return 1;
}

int main(void) {
    long long n;
    scanf("%lld", &n);
    printf("%s\\n", la_nguyen_to(n) ? "YES" : "NO");
    return 0;
}
""",
    "cpp": """\
#include <bits/stdc++.h>
using namespace std;

bool laNguyenTo(long long n) {
    if (n < 2) return false;
    for (long long i = 2; i * i <= n; ++i)
        if (n % i == 0) return false;
    return true;
}

int main() {
    ios_base::sync_with_stdio(false);
    long long n;
    cin >> n;
    cout << (laNguyenTo(n) ? "YES" : "NO") << endl;
    return 0;
}
""",
    "java": """\
import java.util.Scanner;

public class Main {
    static boolean laNguyenTo(long n) {
        if (n < 2) return false;
        for (long i = 2; i * i <= n; i++) {
            if (n % i == 0) return false;
        }
        return true;
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        long n = sc.nextLong();
        System.out.println(laNguyenTo(n) ? "YES" : "NO");
    }
}
""",
}
