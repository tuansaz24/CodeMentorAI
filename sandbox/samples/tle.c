#include <stdio.h>

int main(void) {
    int a, b;
    volatile long long dem = 0;
    scanf("%d %d", &a, &b);
    while (a != b) { /* quên thay đổi a hoặc b nên lặp mãi */
        dem++;
    }
    printf("%lld\n", dem);
    return 0;
}
