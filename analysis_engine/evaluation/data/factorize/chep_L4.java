import java.util.Scanner;

public class Main {
    static int chiaHet(int n, int i) {
        while (n % i == 0) {
            System.out.print(i + " ");
            n = n / i;
        }
        return n;
    }

    static void phanTich(int n) {
        for (int i = 2; i * i <= n; i++) {
            n = chiaHet(n, i);
        }
        if (n > 1) {
            System.out.print(n);
        }
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        phanTich(sc.nextInt());
    }
}
