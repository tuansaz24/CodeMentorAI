#include <cctype>
#include <iostream>
#include <string>
using namespace std;

int main() {
    string s;
    getline(cin, s);
    int i = 0, j = (int)s.size() - 1;
    string kq = "YES";
    while (i < j) {
        if (s[i] == ' ') { i++; continue; }
        if (s[j] == ' ') { j--; continue; }
        if (tolower(s[i]) != tolower(s[j])) {
            kq = "NO";
            break;
        }
        i++;
        j--;
    }
    cout << kq;
}
