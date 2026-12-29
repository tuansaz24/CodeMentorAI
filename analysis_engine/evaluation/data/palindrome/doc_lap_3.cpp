#include <iostream>
#include <stack>
#include <string>
using namespace std;

int main() {
    stack<char> nganXep;
    string cau, gon;
    char c;
    getline(cin, cau);
    for (char x : cau) {
        if (x == ' ') continue;
        c = tolower(x);
        gon.push_back(c);
        nganXep.push(c);
    }
    for (char x : gon) {
        if (x != nganXep.top()) {
            cout << "NO";
            return 0;
        }
        nganXep.pop();
    }
    cout << "YES";
}
