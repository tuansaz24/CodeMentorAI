#include <iostream>
#include <vector>
using namespace std;

void doiCho(int& x, int& y) {
    int tam = x;
    x = y;
    y = tam;
}

void sapXep(vector<int>& a) {
    int n = a.size();
    for (int i = 0; i < n - 1; i++) {
        for (int j = 0; j < n - 1 - i; j++) {
            if (a[j] < a[j + 1]) {
                doiCho(a[j], a[j + 1]);
            }
        }
    }
}

int main() {
    int n;
    cin >> n;
    vector<int> a(n);
    for (int i = 0; i < n; i++) cin >> a[i];
    sapXep(a);
    for (int i = 0; i < n; i++) cout << a[i] << " ";
    return 0;
}
