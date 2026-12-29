// Mã nguồn mẫu cho bài "Two Sum" trong chế độ dữ liệu mẫu. Các bài đều được viết ra để minh họa.
// Sửa mã ở đây thì chạy lại scripts/mock_scan.py để tính lại độ giống nhau.
import type { Language, Tier, Verdict } from "@/lib/types";

export interface MockWork {
  key: string;
  student: string;
  language: Language;
  status: Verdict;
  source: string;
}

export const TWO_SUM_WORKS: MockWork[] = [
  {
    key: "long",
    student: "Trần Đức Long",
    language: "python",
    status: "AC",
    source: `n, k = map(int, input().split())
a = list(map(int, input().split()))
vi_tri_cuoi = {x: i for i, x in enumerate(a)}
for i, x in enumerate(a):
    j = vi_tri_cuoi.get(k - x, -1)
    if j > i:
        print(i, j)
        break
`,
  },
  {
    key: "tuan",
    student: "Vũ Xuân Tuấn",
    language: "python",
    status: "TLE",
    source: `def tim_cap(a, k):
    for i in range(len(a) - 1):
        for j in range(i + 1, len(a)):
            if a[i] + a[j] == k:
                return i, j

n, k = map(int, input().split())
a = list(map(int, input().split()))
i, j = tim_cap(a, k)
print(i, j)
`,
  },
  {
    key: "an",
    student: "Nguyễn Minh An",
    language: "python",
    status: "AC",
    source: `# Bai 2: tim hai chi so co tong bang target
def solve(nums, target):
    # luu lai vi tri cac so da gap
    seen = {}
    for idx in range(len(nums)):
        need = target - nums[idx]
        if need in seen:
            return seen[need], idx
        seen[nums[idx]] = idx
    return -1, -1


size, target = map(int, input().split())
nums = list(map(int, input().split()))
left, right = solve(nums, target)
print(left, right)
`,
  },
  {
    key: "ha",
    student: "Lê Thu Hà",
    language: "python",
    status: "AC",
    source: `def tim_hai_so(day, tong):
    if len(day) < 2:
        return -1, -1
    nho = {}
    dem = 0
    for t in range(len(day)):
        dem = dem + 1
        con_lai = tong - day[t]
        if con_lai in nho:
            return nho[con_lai], t
        nho[day[t]] = t
    return -1, -1

n, tong = map(int, input().split())
day = list(map(int, input().split()))
x, y = tim_hai_so(day, tong)
print(x, y)
`,
  },
  {
    key: "bao",
    student: "Phạm Quốc Bảo",
    language: "python",
    status: "AC",
    source: `n, k = map(int, input().split())
a = list(map(int, input().split()))
thu_tu = sorted(range(n), key=lambda i: a[i])
trai = 0
phai = n - 1
while trai < phai:
    tong = a[thu_tu[trai]] + a[thu_tu[phai]]
    if tong == k:
        break
    if tong < k:
        trai += 1
    else:
        phai -= 1
u, v = thu_tu[trai], thu_tu[phai]
print(min(u, v), max(u, v))
`,
  },
  {
    key: "linh",
    student: "Đỗ Khánh Linh",
    language: "python",
    status: "AC",
    source: `def hai_con_tro(day, can_tim):
    vi_tri = sorted(range(len(day)), key=lambda x: day[x])
    dau = 0
    cuoi = len(day) - 1
    while dau < cuoi:
        s = day[vi_tri[dau]] + day[vi_tri[cuoi]]
        if s == can_tim:
            break
        if s < can_tim:
            dau += 1
        else:
            cuoi -= 1
    return vi_tri[dau], vi_tri[cuoi]


n, can_tim = map(int, input().split())
day = list(map(int, input().split()))
p, q = hai_con_tro(day, can_tim)
print(min(p, q), max(p, q))
`,
  },
  {
    key: "huy",
    student: "Hoàng Gia Huy",
    language: "python",
    status: "WA",
    source: `n, target = map(int, input().split())
arr = [int(x) for x in input().split()]
i = 0
while i < n:
    if target - arr[i] in arr:
        print(i, arr.index(target - arr[i]))
        break
    i += 1
`,
  },
  {
    key: "mai",
    student: "Bùi Ngọc Mai",
    language: "python",
    status: "TLE",
    source: `so_luong, tong = map(int, input().split())
ds = list(map(int, input().split()))
xong = False
for x in range(so_luong):
    for y in range(x + 1, so_luong):
        if ds[x] + ds[y] == tong:
            print(x, y)
            xong = True
            break
    if xong:
        break
`,
  },
  {
    key: "anh",
    student: "Trịnh Đức Anh",
    language: "python",
    status: "AC",
    source: `import sys

data = sys.stdin.read().split()
n = int(data[0])
target = int(data[1])
where = dict()
for pos, raw in enumerate(data[2:2 + n]):
    value = int(raw)
    other = where.get(target - value)
    if other is not None:
        sys.stdout.write(str(other) + " " + str(pos))
        sys.exit(0)
    where.setdefault(value, pos)
`,
  },
  {
    key: "nam",
    student: "Vương Hải Nam",
    language: "python",
    status: "CE",
    source: `n, k = map(int, input().split())
a = list(map(int, input().split())
for i in range(n)
    for j in range(i + 1, n):
        if a[i] + a[j] == k:
            print(i, j)
`,
  },
  {
    key: "dung",
    student: "Cao Thùy Dung",
    language: "python",
    status: "WA",
    source: `print(0, 1)
`,
  },
];

export interface MockReference {
  key: string;
  label: string;
  language: Language;
  tier: Tier;
  source: string;
}

/** Bài khóa trước (đã ẩn danh) và mã giảng viên nạp vào để đối chiếu. */
export const TWO_SUM_REFERENCES: MockReference[] = [
  {
    key: "khoa-truoc-1",
    label: "Khóa trước 1",
    language: "python",
    tier: "historical",
    source: `def tim(mang, x):
    chi_so = sorted(range(len(mang)), key=lambda i: mang[i])
    l = 0
    r = len(mang) - 1
    while l < r:
        tong = mang[chi_so[l]] + mang[chi_so[r]]
        if tong == x:
            break
        if tong < x:
            l += 1
        else:
            r -= 1
    return chi_so[l], chi_so[r]


n, x = map(int, input().split())
mang = list(map(int, input().split()))
i, j = tim(mang, x)
if i > j:
    i, j = j, i
print(i, j)
`,
  },
  {
    key: "ma-mau-1",
    label: "Mã mẫu 1",
    language: "python",
    tier: "seed",
    source: `def two_sum(nums, target):
    lookup = {}
    for i in range(len(nums)):
        complement = target - nums[i]
        if complement in lookup:
            return [lookup[complement], i]
        lookup[nums[i]] = i
    return []


if __name__ == "__main__":
    n, target = map(int, input().split())
    nums = list(map(int, input().split()))
    print(*two_sum(nums, target))
`,
  },
];
