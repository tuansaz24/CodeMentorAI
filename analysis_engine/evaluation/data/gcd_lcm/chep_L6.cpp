#include <iostream>
using namespace std;

int main() {
    long long a, b;
    cin >> a >> b;
    long long tich = a * b;
    while (true) {
        long long r = a % b;
        if (r == 0) break;
        a = b;
        b = r;
    }
    cout << b << " " << tich / b << endl;
    return 0;
}
