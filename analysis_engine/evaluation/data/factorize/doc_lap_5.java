import java.util.Scanner;

public class Main {
    static int uocNhoNhat(int n) {
        int d = 2;
        while (d < n && n % d != 0) d++;
        return d;
    }

    public static void main(String[] args) {
        int n = new Scanner(System.in).nextInt();
        StringBuilder sb = new StringBuilder();
        do {
            int u = uocNhoNhat(n);
            sb.append(u).append(' ');
            n = n / u;
        } while (n != 1);
        System.out.println(sb.toString().trim());
    }
}
