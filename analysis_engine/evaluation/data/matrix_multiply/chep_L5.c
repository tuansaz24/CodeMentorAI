#include <stdio.h>
#define MAX 50

void nhap(int a[MAX][MAX], int n, int m) {
    int i = 0;
    while (i < n) {
        for (int j = 0; j < m; j++) scanf("%d", &a[i][j]);
        i++;
    }
}

void nhan(int a[MAX][MAX], int b[MAX][MAX], int c[MAX][MAX], int n, int m, int p) {
    int i = 0;
    while (i < n) {
        int j = 0;
        while (j < p) {
            int k = 0;
            c[i][j] = 0;
            while (k < m) {
                c[i][j] = c[i][j] + b[k][j] * a[i][k];
                k++;
            }
            j++;
        }
        i++;
    }
}

int main() {
    int a[MAX][MAX], b[MAX][MAX], c[MAX][MAX];
    int n, m, p;
    scanf("%d %d %d", &n, &m, &p);
    nhap(a, n, m);
    nhap(b, m, p);
    nhan(a, b, c, n, m, p);
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < p; j++) printf("%d ", c[i][j]);
        printf("\n");
    }
    return 0;
}
