import java.util.Scanner;

public class Main {
    static void phanTich(int n) {
        int i = 2;
        while (i <= n / i) {
            if (n % i != 0) {
                i += 1;
            } else {
                System.out.print(i + " ");
                n /= i;
            }
        }
        if (n != 1) {
            System.out.print(n);
        }
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        int n = sc.nextInt();
        phanTich(n);
    }
}
