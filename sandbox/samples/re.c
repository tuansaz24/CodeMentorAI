#include <stdio.h>

int main(void) {
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d\n", a / (b - 5)); /* chia cho 0 khi b = 5 */
    return 0;
}
