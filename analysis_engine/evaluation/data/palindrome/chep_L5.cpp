#include <iostream>
#include <string>
using namespace std;

bool doiXung(string s) {
    string t = "";
    int i = 0;
    while (i < s.length()) {
        if (s[i] == ' ') {
            i++;
            continue;
        }
        t = t + (char)tolower(s[i]);
        i++;
    }
    int phai = t.length() - 1;
    for (int trai = 0; trai < phai; trai++) {
        if (t[trai] != t[phai]) return false;
        phai = phai - 1;
    }
    return true;
}

int main() {
    string s;
    getline(cin, s);
    if (doiXung(s)) cout << "YES";
    else cout << "NO";
    return 0;
}
