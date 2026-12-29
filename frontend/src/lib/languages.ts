import type { Language } from "./types";

const BY_EXTENSION: Record<string, Language> = {
  py: "python",
  c: "c",
  h: "c",
  cpp: "cpp",
  cc: "cpp",
  cxx: "cpp",
  hpp: "cpp",
  java: "java",
};

export function languageOfFile(name: string): Language | undefined {
  return BY_EXTENSION[name.split(".").at(-1)?.toLowerCase() ?? ""];
}

/** Khung bắt đầu cho từng ngôn ngữ, đủ để đọc dữ liệu và in kết quả. */
export const STARTER_CODE: Record<Language, string> = {
  python: `def main():
    # Viết lời giải ở đây
    pass


main()
`,
  cpp: `#include <bits/stdc++.h>
using namespace std;

int main() {
    // Viết lời giải ở đây
    return 0;
}
`,
  c: `#include <stdio.h>

int main(void) {
    // Viết lời giải ở đây
    return 0;
}
`,
  java: `import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // Viết lời giải ở đây
    }
}
`,
};
