#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<int> a;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        int vt = i;
        a.push_back(x);
        while (vt > 0 && a[vt - 1] < x) {
            a[vt] = a[vt - 1];
            vt--;
        }
        a[vt] = x;
    }
    for (int x : a) cout << x << " ";
}
