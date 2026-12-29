import java.util.Scanner;

public class Main {
    static void tachThuaSo(int so) {
        int batDau = 2;
        int soLuong = 0;
        for (int uoc = batDau; uoc * uoc <= so; uoc++) {
            while (so % uoc == 0) {
                soLuong++;
                System.out.print(uoc + " ");
                so = so / uoc;
            }
        }
        if (so > 1) {
            soLuong++;
            System.out.print(so);
        }
    }

    public static void main(String[] args) {
        Scanner banPhim = new Scanner(System.in);
        int so = banPhim.nextInt();
        tachThuaSo(so);
    }
}
