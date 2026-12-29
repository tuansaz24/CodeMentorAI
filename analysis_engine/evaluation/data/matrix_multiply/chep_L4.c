#include <stdio.h>
#define MAX 50

void nhap(int a[MAX][MAX], int n, int m) {
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            scanf("%d", &a[i][j]);
}

int tinhO(int a[MAX][MAX], int b[MAX][MAX], int i, int j, int m) {
    int o = 0;
    for (int k = 0; k < m; k++) {
        o += a[i][k] * b[k][j];
    }
    return o;
}

void nhan(int a[MAX][MAX], int b[MAX][MAX], int c[MAX][MAX], int n, int m, int p) {
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < p; j++) {
            c[i][j] = tinhO(a, b, i, j, m);
        }
    }
}

void in(int c[MAX][MAX], int n, int p) {
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < p; j++) printf("%d ", c[i][j]);
        printf("\n");
    }
}

int main() {
    int a[MAX][MAX], b[MAX][MAX], c[MAX][MAX], n, m, p;
    scanf("%d %d %d", &n, &m, &p);
    nhap(a, n, m);
    nhap(b, m, p);
    nhan(a, b, c, n, m, p);
    in(c, n, p);
    return 0;
}
