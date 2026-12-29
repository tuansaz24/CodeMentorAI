#include <stdio.h>

int main() {
    int n, m, p;
    scanf("%d %d %d", &n, &m, &p);
    int A[n][m], B[m][p], C[n][p];
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) scanf("%d", &A[i][j]);
    for (int i = 0; i < m; i++)
        for (int j = 0; j < p; j++) scanf("%d", &B[i][j]);
    for (int i = 0; i < n; i++)
        for (int j = 0; j < p; j++) C[i][j] = 0;
    for (int i = 0; i < n; i++)
        for (int k = 0; k < m; k++) {
            int heSo = A[i][k];
            if (heSo == 0) continue;
            for (int j = 0; j < p; j++) C[i][j] += heSo * B[k][j];
        }
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < p; j++) printf("%d ", C[i][j]);
        puts("");
    }
}
