#include <iostream>
#include <vector>
using namespace std;

void merge_sort(vector<int>& v, int l, int r) {
    if (l >= r) return;
    int m = (l + r) / 2;
    merge_sort(v, l, m);
    merge_sort(v, m + 1, r);
    vector<int> tmp;
    int i = l, j = m + 1;
    while (i <= m || j <= r) {
        if (j > r || (i <= m && v[i] >= v[j])) tmp.push_back(v[i++]);
        else tmp.push_back(v[j++]);
    }
    for (int k = 0; k < (int)tmp.size(); k++) v[l + k] = tmp[k];
}

int main() {
    int n;
    cin >> n;
    vector<int> v(n);
    for (int i = 0; i < n; i++) cin >> v[i];
    merge_sort(v, 0, n - 1);
    for (int x : v) cout << x << " ";
}
