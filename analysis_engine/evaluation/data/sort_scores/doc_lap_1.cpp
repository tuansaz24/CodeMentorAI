#include <algorithm>
#include <functional>
#include <iostream>
#include <vector>

int main() {
    int n;
    std::cin >> n;
    std::vector<int> scores(n);
    for (int& s : scores) std::cin >> s;
    std::sort(scores.begin(), scores.end(), std::greater<int>());
    for (int s : scores) std::cout << s << ' ';
}
