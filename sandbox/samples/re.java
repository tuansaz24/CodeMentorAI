import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        int[] day = {in.nextInt(), in.nextInt()};
        int tong = 0;
        for (int i = 0; i <= day.length; i++) { // chạy quá một phần tử
            tong += day[i];
        }
        System.out.println(tong);
    }
}
