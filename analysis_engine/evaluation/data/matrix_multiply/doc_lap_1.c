#include <stdio.h>
#include <stdlib.h>

int *docMaTran(int hang, int cot) {
    int *p = malloc(hang * cot * sizeof(int));
    for (int i = 0; i < hang * cot; i++) scanf("%d", p + i);
    return p;
}

int main(void) {
    int n, m, p;
    scanf("%d%d%d", &n, &m, &p);
    int *a = docMaTran(n, m);
    int *b = docMaTran(m, p);
    for (int o = 0; o < n * p; o++) {
        int i = o / p, j = o % p, s = 0;
        for (int k = 0; k < m; k++) s += a[i * m + k] * b[k * p + j];
        printf(j == p - 1 ? "%d \n" : "%d ", s);
    }
    free(a);
    free(b);
}
