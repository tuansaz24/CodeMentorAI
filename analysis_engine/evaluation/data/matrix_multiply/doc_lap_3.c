#include <stdio.h>

int a[60][60], cotB[60][60];

int main() {
    int n, m, p, i, j, k;
    scanf("%d %d %d", &n, &m, &p);
    for (i = 0; i < n; i++)
        for (j = 0; j < m; j++) scanf("%d", &a[i][j]);
    /* luu B theo cot de nhan nhanh hon */
    for (i = 0; i < m; i++)
        for (j = 0; j < p; j++) scanf("%d", &cotB[j][i]);
    for (i = 0; i < n; i++) {
        for (j = 0; j < p; j++) {
            int *x = a[i], *y = cotB[j], tong = 0;
            for (k = m; k > 0; k--) tong += *x++ * *y++;
            printf("%d ", tong);
        }
        printf("\n");
    }
    return 0;
}
