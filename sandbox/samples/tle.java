import java.util.Scanner;

public class Main {
    static int dem;

    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        int a = in.nextInt();
        int b = in.nextInt();
        while (a != b) { // quên thay đổi a hoặc b nên lặp mãi
            dem++;
        }
        System.out.println(dem);
    }
}
