import java.util.Scanner;

public class Main {
    static void inThuaSo(int n, int tu) {
        if (n == 1) return;
        if (tu * tu > n) {
            System.out.print(n);
        } else if (n % tu == 0) {
            System.out.print(tu + " ");
            inThuaSo(n / tu, tu);
        } else {
            inThuaSo(n, tu + 1);
        }
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        inThuaSo(sc.nextInt(), 2);
    }
}
