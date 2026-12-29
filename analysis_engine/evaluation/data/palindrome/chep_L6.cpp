#include <iostream>
#include <string>
using namespace std;

int main() {
    string s, t = "";
    getline(cin, s);
    for (int i = 0; i < s.length(); i++) {
        if (s[i] != ' ') t += tolower(s[i]);
    }
    int trai = 0, phai = t.length() - 1;
    bool dung = true;
    while (trai < phai && dung) {
        dung = t[trai] == t[phai];
        trai++;
        phai--;
    }
    if (dung) cout << "YES";
    else cout << "NO";
    return 0;
}
