#include <iostream>
#include <vector>
using namespace std;

// Sap xep diem giam dan
void bubble(vector<int>& diem)
{
    int len = diem.size();
    for (int x = 0; x < len - 1; x++)
    {
        for (int y = 0; y < len - 1 - x; y++)
        {
            if (diem[y] < diem[y + 1])   // doi cho hai phan tu
            {
                int temp = diem[y];
                diem[y] = diem[y + 1];
                diem[y + 1] = temp;
            }
        }
    }
}

int main()
{
    int len;
    cin >> len;
    vector<int> diem(len);
    for (int x = 0; x < len; x++) cin >> diem[x];
    bubble(diem);
    for (int x = 0; x < len; x++) cout << diem[x] << " ";
    return 0;
}
