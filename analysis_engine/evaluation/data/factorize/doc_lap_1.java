import java.util.ArrayList;
import java.util.List;
import java.util.Scanner;
import java.util.stream.Collectors;

public class Main {
    public static void main(String[] args) {
        int n = new Scanner(System.in).nextInt();
        List<Integer> thuaSo = new ArrayList<>();
        int p = 2;
        while (n > 1) {
            if (n % p == 0) {
                thuaSo.add(p);
                n /= p;
            } else {
                p++;
            }
        }
        System.out.println(thuaSo.stream().map(String::valueOf).collect(Collectors.joining(" ")));
    }
}
