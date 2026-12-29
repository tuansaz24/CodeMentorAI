#include <iostream>
using namespace std;

int main() {
    char ch;
    char a[1000];
    int n = 0;
    while (cin.get(ch) && ch != '\n') {
        if (ch >= 'A' && ch <= 'Z') ch = ch + 32;
        if (ch != ' ') a[n++] = ch;
    }
    int sai = 0;
    for (int i = 0; i < n / 2; i++) {
        if (a[i] != a[n - 1 - i]) sai++;
    }
    if (sai == 0) cout << "YES";
    else cout << "NO";
    return 0;
}
