import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        int n = sc.nextInt();
        while (n % 2 == 0) {
            System.out.print("2 ");
            n >>= 1;
        }
        for (int le = 3; (long) le * le <= n; le += 2) {
            while (n % le == 0) {
                System.out.print(le + " ");
                n /= le;
            }
        }
        if (n > 2) System.out.print(n);
    }
}
