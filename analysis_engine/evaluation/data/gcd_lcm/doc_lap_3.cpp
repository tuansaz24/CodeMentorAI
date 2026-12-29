#include <iostream>
using namespace std;

int main() {
    long long a, b, uoc = 1;
    cin >> a >> b;
    for (long long i = 1; i <= a && i <= b; i++) {
        if (a % i == 0 && b % i == 0) uoc = i;
    }
    cout << uoc << " " << (a * b) / uoc << endl;
    return 0;
}
