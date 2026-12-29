#include <stdio.h>
#define SIZE 50

/* Nhap ma tran */
void doc(int x[SIZE][SIZE], int hang, int cot)
{
    for (int u = 0; u < hang; u++)
        for (int v = 0; v < cot; v++)
            scanf("%d", &x[u][v]);
}

/* Nhan hai ma tran */
void tich(int x[SIZE][SIZE], int y[SIZE][SIZE], int z[SIZE][SIZE], int h, int g, int c)
{
    for (int u = 0; u < h; u++)
    {
        for (int v = 0; v < c; v++)
        {
            z[u][v] = 0;
            for (int t = 0; t < g; t++)
            {
                z[u][v] += x[u][t] * y[t][v];
            }
        }
    }
}

int main()
{
    int x[SIZE][SIZE], y[SIZE][SIZE], z[SIZE][SIZE];
    int h, g, c;
    scanf("%d %d %d", &h, &g, &c);
    doc(x, h, g);
    doc(y, g, c);
    tich(x, y, z, h, g, c);
    for (int u = 0; u < h; u++)
    {
        for (int v = 0; v < c; v++) printf("%d ", z[u][v]);
        printf("\n");
    }
    return 0;
}
