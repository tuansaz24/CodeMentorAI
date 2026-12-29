#include <iostream>
#include <vector>
using namespace std;

void sapXep(vector<int>& a) {
    bool daDoi = true;
    int cuoi = a.size() - 1;
    while (daDoi) {
        daDoi = false;
        for (int j = 0; j < cuoi; j++) {
            if (a[j] < a[j + 1]) {
                int tam = a[j];
                a[j] = a[j + 1];
                a[j + 1] = tam;
                daDoi = true;
            }
        }
        cuoi--;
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
