#include <iostream>
using namespace std;

long long timUoc(long long m, long long n) {
    long long du;
    int soBuoc = 0;
    while (n != 0) {
        du = m % n;
        m = n;
        n = du;
        soBuoc++;
    }
    return m;
}

int main() {
    long long m, n, uoc, boi;
    cin >> m >> n;
    uoc = timUoc(m, n);
    boi = m / uoc * n;
    cout << uoc << " " << boi << endl;
    return 0;
}
