#include <iostream>
#include <utility>
using namespace std;

long long tinhUcln(long long lon, long long nho) {
    if (lon < nho) swap(lon, nho);
    while (nho) {
        lon %= nho;
        swap(lon, nho);
    }
    return lon;
}

int main() {
    long long m, n;
    cin >> m >> n;
    const long long uoc = tinhUcln(m, n);
    cout << uoc << ' ' << m * (n / uoc);
}
