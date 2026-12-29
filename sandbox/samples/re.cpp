#include <iostream>
#include <vector>
using namespace std;

int main() {
    vector<int> day(2);
    cin >> day[0] >> day[1];
    cout << day.at(2) << endl; // chỉ số hợp lệ là 0 và 1
    return 0;
}
