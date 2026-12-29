#include <iostream>
using namespace std;

long long ucln(long long a, long long b) {
    while (b != 0) {
        long long r = a % b;
        a = b;
        b = r;
    }
    return a;
}

int main() {
    long long a, b;
    cin >> a >> b;
    long long u = ucln(a, b);
    long long boi = a / u * b;
    cout << u << " " << boi << endl;
    return 0;
}
