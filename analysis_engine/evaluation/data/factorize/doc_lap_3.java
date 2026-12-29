import java.util.Scanner;

public class Main {
    static boolean laNguyenTo(int x) {
        for (int i = 2; i <= Math.sqrt(x); i++)
            if (x % i == 0) return false;
        return x >= 2;
    }

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        int n = sc.nextInt();
        int con = n;
        for (int i = 2; i <= con; i++) {
            if (!laNguyenTo(i)) continue;
            while (con % i == 0) {
                System.out.print(i + " ");
                con /= i;
            }
        }
    }
}
