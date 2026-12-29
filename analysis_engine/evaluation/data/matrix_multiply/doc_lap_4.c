#include <stdio.h>

typedef struct {
    int hang, cot;
    long o[50][50];
} MaTran;

MaTran doc(int hang, int cot) {
    MaTran mt;
    mt.hang = hang;
    mt.cot = cot;
    for (int i = 0; i < hang; i++)
        for (int j = 0; j < cot; j++) scanf("%ld", &mt.o[i][j]);
    return mt;
}

MaTran tich(MaTran x, MaTran y) {
    MaTran kq = {x.hang, y.cot};
    for (int i = 0; i < x.hang; i++)
        for (int j = 0; j < y.cot; j++) {
            long s = 0;
            for (int k = 0; k < x.cot; k++) s += x.o[i][k] * y.o[k][j];
            kq.o[i][j] = s;
        }
    return kq;
}

int main() {
    int n, m, p;
    scanf("%d %d %d", &n, &m, &p);
    MaTran a = doc(n, m), b = doc(m, p), c = tich(a, b);
    for (int i = 0; i < c.hang; i++) {
        for (int j = 0; j < c.cot; j++) printf("%ld ", c.o[i][j]);
        printf("\n");
    }
}
