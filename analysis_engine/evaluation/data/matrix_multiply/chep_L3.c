#include <stdio.h>
#define N 100

int a[N][N], b[N][N], c[N][N];

void nhapMaTran(int m[N][N], int hang, int cot) {
    int i, j;
    for (i = 0; i < hang; i++)
        for (j = 0; j < cot; j++)
            scanf("%d", &m[i][j]);
}

void nhanMaTran(int x[N][N], int y[N][N], int z[N][N], int n, int m, int p) {
    int i, j, k, tong;
    for (i = 0; i < n; i++) {
        for (j = 0; j < p; j++) {
            tong = 0;
            for (k = 0; k < m; k++) {
                tong += x[i][k] * y[k][j];
            }
            z[i][j] = tong;
        }
    }
}

int main() {
    int n, m, p, i, j;
    scanf("%d %d %d", &n, &m, &p);
    nhapMaTran(a, n, m);
    nhapMaTran(b, m, p);
    nhanMaTran(a, b, c, n, m, p);
    for (i = 0; i < n; i++) {
        for (j = 0; j < p; j++) printf("%d ", c[i][j]);
        printf("\n");
    }
    return 0;
}
