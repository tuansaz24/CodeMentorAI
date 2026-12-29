#include <iostream>
#include <string>
using namespace std;

bool doiXung(string s) {
    string t = "";
    for (int i = 0; i < s.length(); i++) {
        if (s[i] != ' ') t += tolower(s[i]);
    }
    int trai = 0, phai = t.length() - 1;
    while (trai < phai) {
        if (t[trai] != t[phai]) return false;
        trai++;
        phai--;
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
