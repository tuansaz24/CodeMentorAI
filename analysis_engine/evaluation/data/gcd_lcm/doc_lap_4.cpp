#include <bits/stdc++.h>
using namespace std;

int main() {
    long long a, b;
    cin >> a >> b;
    long long bn = max(a, b);
    while (bn % a != 0 || bn % b != 0) {
        bn += max(a, b);
    }
    cout << a * b / bn << " " << bn;
}
