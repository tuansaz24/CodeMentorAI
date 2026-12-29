import java.util.Scanner;

public class Main {
    static String phanTich(int n) {
        String kq = "";
        for (int i = 2; i * i <= n; i++) {
            while (n % i == 0) {
                kq = kq + i + " ";
                n = n / i;
            }
        }
        if (n > 1) {
            kq = kq + n;
        }
        return kq;
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        int n = sc.nextInt();
        System.out.print(phanTich(n));
    }
}
