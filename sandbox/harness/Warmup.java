// Chỉ dùng lúc dựng image: dịch thử tệp này một lần để biết javac cần những lớp nào, rồi lưu sẵn các lớp đó.
// Càng giống bài sinh viên hay viết thì lần dịch thật càng nhanh.
import java.io.*;
import java.util.*;
import java.util.stream.*;

public class Warmup {
    record Pair(int first, int second) {}

    interface Operation {
        long apply(long a, long b);
    }

    static class Counter<T extends Comparable<T>> {
        private final Map<T, Integer> counts = new TreeMap<>();

        void add(T key) {
            counts.merge(key, 1, Integer::sum);
        }

        int get(T key) {
            return counts.getOrDefault(key, 0);
        }
    }

    static int gcd(int a, int b) {
        return b == 0 ? a : gcd(b, a % b);
    }

    public static void main(String[] args) throws IOException {
        Scanner in = new Scanner(System.in);
        BufferedReader reader = new BufferedReader(new InputStreamReader(System.in));
        StringTokenizer tokens = new StringTokenizer("3 5");
        int n = Integer.parseInt(tokens.nextToken());
        long[] values = new long[n + 1];
        for (int i = 0; i < values.length; i++) {
            values[i] = in.hasNextInt() ? in.nextInt() : i * 2L;
        }
        Arrays.sort(values);
        List<Long> list = new ArrayList<>();
        for (long value : values) {
            list.add(value);
        }
        Collections.sort(list, (x, y) -> Long.compare(y, x));
        Deque<Pair> queue = new ArrayDeque<>();
        queue.add(new Pair(1, 2));
        while (!queue.isEmpty()) {
            Pair pair = queue.poll();
            System.out.println(pair.first() + pair.second());
        }
        Counter<String> counter = new Counter<>();
        counter.add("a");
        Operation sum = (a, b) -> a + b;
        String text = list.stream().map(String::valueOf).collect(Collectors.joining(" "));
        StringBuilder output = new StringBuilder(text);
        output.append(sum.apply(1, 2)).append(counter.get("a")).append(gcd(12, 18));
        try {
            System.out.printf("%s %.2f%n", output, Math.sqrt(n));
        } catch (RuntimeException error) {
            System.err.println(error.getMessage());
        }
        switch (n) {
            case 1:
                break;
            default:
                System.out.println(reader.ready() ? "YES" : "NO");
        }
    }
}
