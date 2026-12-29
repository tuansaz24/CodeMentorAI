#include <iostream>
#include <string>
using namespace std;

bool kiemTra(string xau) {
    char kyTu;
    int doDai = xau.length();
    string moi = "";
    for (int i = 0; i < doDai; i++) {
        kyTu = xau[i];
        if (kyTu != ' ') moi += tolower(kyTu);
    }
    int phai = moi.length() - 1;
    int trai = 0;
    while (trai < phai) {
        if (moi[trai] != moi[phai]) return false;
        trai++;
        phai--;
    }
    return true;
}

int main() {
    string xau;
    getline(cin, xau);
    bool kq = kiemTra(xau);
    if (kq) cout << "YES";
    else cout << "NO";
    return 0;
}
