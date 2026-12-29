#include <stdio.h>
#define MAX 50

int main() {
    int a[MAX][MAX], b[MAX][MAX];
    int n, m, p;
    scanf("%d %d %d", &n, &m, &p);
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) scanf("%d", &a[i][j]);
    for (int i = 0; i < m; i++)
        for (int j = 0; j < p; j++) scanf("%d", &b[i][j]);
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < p; j++) {
            int c = 0;
            for (int k = 0; k < m; k++) {
                c += a[i][k] * b[k][j];
            }
            printf("%d ", c);
        }
        printf("\n");
    }
    return 0;
}
