#include <iostream>
#include <vector>
using namespace std;

int main() {
    vector<long long> day;
    for (long long i = 0; i >= 0; i++) { // không có điều kiện dừng nên mảng lớn mãi
        day.push_back(i);
    }
    cout << day.size() << endl;
    return 0;
}
