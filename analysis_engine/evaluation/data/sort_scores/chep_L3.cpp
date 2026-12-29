#include <iostream>
#include <vector>
using namespace std;

void xepGiam(vector<int>& d) {
    int tam;
    int soLanDoi = 0;
    int m = d.size();
    for (int i = 0; i < m - 1; i++) {
        for (int j = 0; j < m - 1 - i; j++) {
            if (d[j] < d[j + 1]) {
                tam = d[j];
                d[j] = d[j + 1];
                d[j + 1] = tam;
                soLanDoi++;
            }
        }
    }
}

int main() {
    int m;
    cin >> m;
    vector<int> d(m);
    for (int i = 0; i < m; i++) cin >> d[i];
    xepGiam(d);
    for (int i = 0; i < m; i++) cout << d[i] << " ";
    return 0;
}
