import java.util.ArrayList;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        List<int[]> day = new ArrayList<>();
        while (true) { // giữ lại mọi mảng đã tạo nên bộ dọn rác không thu hồi được
            day.add(new int[100_000]);
        }
    }
}
