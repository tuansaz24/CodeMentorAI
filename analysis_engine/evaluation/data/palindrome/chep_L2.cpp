#include <iostream>
#include <string>
using namespace std;

/* Kiem tra chuoi doi xung, bo qua dau cach va chu hoa */
bool check(string str)
{
    string tmp = "";
    for (int k = 0; k < str.length(); k++)
    {
        if (str[k] != ' ')
            tmp += tolower(str[k]);
    }
    int l = 0, r = tmp.length() - 1;
    while (l < r)
    {
        if (tmp[l] != tmp[r])
            return false;
        l++;
        r--;
    }
    return true;
}

int main()
{
    string str;
    getline(cin, str);
    if (check(str)) cout << "YES";
    else cout << "NO";
    return 0;
}
