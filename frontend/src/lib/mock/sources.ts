// Mã nguồn mẫu cho bài "Two Sum" trong chế độ dữ liệu mẫu. Tên sinh viên là tên đặt ra để minh họa.
import type { Language, Verdict } from "@/lib/types";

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
    source: `def tim_cap(a, k):
    vi_tri = {}
    for i in range(len(a)):
        can = k - a[i]
        if can in vi_tri:
            return vi_tri[can], i
        vi_tri[a[i]] = i
    return -1, -1

n, k = map(int, input().split())
a = list(map(int, input().split()))
i, j = tim_cap(a, k)
print(i, j)
`,
  },
  {
    key: "tuan",
    student: "Vũ Xuân Tuấn",
    language: "python",
    status: "TLE",
    source: `n, k = map(int, input().split())
a = list(map(int, input().split()))
tim_thay = False
for i in range(n):
    for j in range(i + 1, n):
        if a[i] + a[j] == k:
            print(i, j)
            tim_thay = True
            break
    if tim_thay:
        break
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
