#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    long long tong = 0;
    for (;;) { /* xin thêm bộ nhớ mãi mà không trả lại */
        char *khoi = malloc(1 << 20);
        if (khoi == NULL) {
            break;
        }
        memset(khoi, 1, 1 << 20);
        tong += khoi[123];
    }
    printf("%lld\n", tong);
    return 0;
}
