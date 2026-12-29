#include <iostream>
#include <vector>
using namespace std;

void sapXep(vector<int>& a) {
    int n = a.size();
    int i = 0;
    while (i < n - 1) {
        int j = 0;
        while (j < n - i - 1) {
            if (a[j + 1] > a[j]) {
                int tam = a[j + 1];
                a[j + 1] = a[j];
                a[j] = tam;
            }
            j = j + 1;
        }
        i = i + 1;
    }
}

int main() {
    int n;
    cin >> n;
    vector<int> a(n);
    for (int i = 0; i < n; i++) cin >> a[i];
    sapXep(a);
    for (int x : a) cout << x << " ";
    return 0;
}
