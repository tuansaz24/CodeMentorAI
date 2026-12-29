#include <iostream>
using namespace std;

int main() {
    long long a, b;
    cin >> a >> b;
    long long x = a, y = b;
    while (x != y) {
        if (x > y) x = x - y;
        else y = y - x;
    }
    cout << x << " " << a / x * b;
    return 0;
}
