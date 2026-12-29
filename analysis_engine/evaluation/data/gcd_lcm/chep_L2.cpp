#include <iostream>
using namespace std;

// Thuat toan Euclid
long long gcd_(long long x, long long y)
{
    while (y != 0)
    {
        long long du = x % y;   // so du
        x = y;
        y = du;
    }
    return x;
}

int main()
{
    long long x, y;
    cin >> x >> y;
    long long g = gcd_(x, y);
    long long l = x / g * y;
    cout << g << " " << l << endl;
    return 0;
}
