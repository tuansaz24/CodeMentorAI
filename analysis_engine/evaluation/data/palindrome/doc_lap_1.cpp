#include <algorithm>
#include <iostream>
#include <string>
using namespace std;

int main() {
    string line;
    getline(cin, line);
    line.erase(remove(line.begin(), line.end(), ' '), line.end());
    transform(line.begin(), line.end(), line.begin(), ::tolower);
    string rev(line.rbegin(), line.rend());
    cout << (line == rev ? "YES" : "NO");
}
