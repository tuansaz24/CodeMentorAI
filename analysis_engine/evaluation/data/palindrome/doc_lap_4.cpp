#include <iostream>
#include <string>
using namespace std;

bool deQuy(const string& s, int l, int r) {
    if (l >= r) return true;
    if (s[l] == ' ') return deQuy(s, l + 1, r);
    if (s[r] == ' ') return deQuy(s, l, r - 1);
    return tolower(s[l]) == tolower(s[r]) && deQuy(s, l + 1, r - 1);
}

int main() {
    string s;
    getline(cin, s);
    puts(deQuy(s, 0, s.size() - 1) ? "YES" : "NO");
}
