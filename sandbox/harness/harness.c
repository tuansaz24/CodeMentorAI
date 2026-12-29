/*
 * Chương trình trông coi, chạy trong container chấm bài và là tiến trình số 1 ở đó.
 *
 * Judge Worker gửi việc qua stdin, nhận kết quả qua stdout. Mỗi lệnh là một dòng chữ,
 * theo sau là dữ liệu có độ dài biết trước:
 *
 *   FILE <đường dẫn> <số byte>\n<nội dung>
 *   EXEC <thư mục> <cpu ms> <đồng hồ ms> <bộ nhớ KB> <ngăn xếp KB>
 *        <stdout tối đa> <stderr tối đa> <số byte stdin> <số tham số>\n
 *        <mỗi tham số một dòng><nội dung stdin>
 *
 * Sau mỗi EXEC, chương trình trả về:
 *
 *   DONE <lý do dừng> <mã thoát> <tín hiệu> <cpu ms> <đồng hồ ms> <bộ nhớ KB>
 *        <số byte stdout giữ lại> <tổng số byte stdout> <số byte stderr giữ lại>\n
 *        <stdout><stderr>
 *
 * Lý do dừng: exit, signal, cpu, wall, memory. Chương trình này chỉ đo và chặn, việc kết luận
 * AC/WA/TLE... nằm ở phía Worker. Đáp án không bao giờ được gửi vào đây.
 *
 * Bài nộp chạy cùng người dùng với chương trình này nhưng không phá được nó:
 *   - nhân Linux không cho tiến trình trong container gửi SIGKILL cho tiến trình số 1;
 *   - PR_SET_DUMPABLE = 0 nên không đọc được bộ nhớ và các tệp đang mở của nó qua /proc/1;
 *   - bài nộp chỉ được giữ đúng ba đường ống stdin, stdout, stderr dành cho nó.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

/* Tăng cùng lúc với container.py mỗi khi mã Python mới không dùng được image cũ nữa. */
#define PROTOCOL_VERSION 2
#define WORK_DIR "/work"
#define RUN_DIR WORK_DIR "/run"

#define TICK_MS 5
#define PIPE_BYTES (1 << 20)
#define DRAIN_BYTES_PER_TICK (8 << 20)
#define MAX_FILE_BYTES (64UL << 20)
#define MAX_OPEN_FILES 256
#define MAX_ARGS 64
#define MAX_LINE 4096
#define MAX_DEPTH 100
#define SHARED_MEMORY_SLACK_KB 8192 /* sai số của thống kê cgroup, và phần nhân Linux dùng cho mỗi tiến trình */

struct job {
    char cwd[256];
    long cpu_ms;
    long wall_ms;
    long memory_kb;
    long stack_kb;
    size_t stdout_limit;
    size_t stderr_limit;
    size_t stdin_size;
    int argc;
    char *argv[MAX_ARGS + 1];
};

struct capture {
    int fd;
    char *data;
    size_t limit;
    size_t kept;
    uint64_t total;
};

static char scratch[1 << 16];

static _Noreturn void die(const char *format, ...)
{
    int error = errno;
    va_list args;
    va_start(args, format);
    fputs("harness: ", stderr);
    vfprintf(stderr, format, args);
    fprintf(stderr, " (%s)\n", strerror(error));
    va_end(args);
    exit(70);
}

/* ---------- Đọc và ghi với Worker ---------- */

static char input[1 << 16];
static size_t input_start, input_end;

/* Trả về 0 khi Worker đã đóng đường ống. */
static size_t refill(void)
{
    ssize_t n;
    do {
        n = read(STDIN_FILENO, input, sizeof input);
    } while (n < 0 && errno == EINTR);
    if (n < 0)
        die("read stdin");
    input_start = 0;
    input_end = (size_t)n;
    return input_end;
}

static int read_line(char *line, size_t size)
{
    size_t length = 0;
    for (;;) {
        if (input_start == input_end && refill() == 0) {
            if (length)
                die("stdin closed in the middle of a line");
            return 0;
        }
        char c = input[input_start++];
        if (c == '\n')
            break;
        if (length + 1 == size)
            die("line too long");
        line[length++] = c;
    }
    line[length] = '\0';
    return 1;
}

static void write_all(int fd, const char *data, size_t size)
{
    while (size) {
        ssize_t n = write(fd, data, size);
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0)
            die("write");
        data += n;
        size -= (size_t)n;
    }
}

/* Chép thẳng `size` byte tiếp theo của stdin sang một tệp. */
static void copy_input(int fd, size_t size)
{
    while (size) {
        if (input_start == input_end && refill() == 0)
            die("stdin closed in the middle of a payload");
        size_t chunk = input_end - input_start;
        if (chunk > size)
            chunk = size;
        write_all(fd, input + input_start, chunk);
        input_start += chunk;
        size -= chunk;
    }
}

/* ---------- Đo ---------- */

static int64_t now_us(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (int64_t)t.tv_sec * 1000000 + t.tv_nsec / 1000;
}

static int64_t cpu_us(clockid_t clock)
{
    struct timespec t;
    if (clock_gettime(clock, &t) != 0)
        return 0;
    return (int64_t)t.tv_sec * 1000000 + t.tv_nsec / 1000;
}

static int64_t timeval_us(struct timeval t)
{
    return (int64_t)t.tv_sec * 1000000 + t.tv_usec;
}

static long resident_kb(pid_t pid)
{
    char path[64];
    long size, resident = 0;
    snprintf(path, sizeof path, "/proc/%d/statm", (int)pid);
    FILE *f = fopen(path, "re");
    if (!f)
        return 0;
    if (fscanf(f, "%ld %ld", &size, &resident) != 2)
        resident = 0;
    fclose(f);
    return resident * (sysconf(_SC_PAGESIZE) / 1024);
}

/* Cộng các dòng có tên nằm trong `names` của một tệp thống kê cgroup. */
static long cgroup_sum(const char *path, const char *names)
{
    char name[64], wanted[66];
    long value, sum = 0;
    FILE *f = fopen(path, "re");
    if (!f)
        return 0;
    while (fscanf(f, "%63s %ld", name, &value) == 2) {
        snprintf(wanted, sizeof wanted, " %s ", name);
        if (strstr(names, wanted))
            sum += value;
    }
    fclose(f);
    return sum;
}

/* Số lần nhân Linux phải giết tiến trình vì container hết bộ nhớ. */
static long oom_kills(void)
{
    return cgroup_sum("/sys/fs/cgroup/memory.events", " oom_kill ");
}

/* Bộ nhớ của mọi tiến trình trong container cộng lại, kể cả bộ nhớ chia sẻ và tệp trong /work. */
static long container_kb(void)
{
    return cgroup_sum("/sys/fs/cgroup/memory.stat", " anon shmem kernel ") / 1024;
}

/* ---------- Dữ liệu bài nộp in ra ---------- */

/* MADV_DONTFORK: tiến trình con không mang theo vùng này, nên bộ nhớ đo được chỉ là của bài nộp. */
static struct capture open_capture(int fd, size_t limit)
{
    struct capture c = {.fd = fd, .limit = limit};
    c.data = mmap(NULL, limit + 1, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (c.data == MAP_FAILED)
        die("mmap");
    madvise(c.data, limit + 1, MADV_DONTFORK);
    return c;
}

/* Phần vượt giới hạn vẫn được đọc rồi bỏ đi, nên vòng lặp in vô hạn dừng vì hết giờ chứ không kẹt. */
static void drain(struct capture *c, size_t budget)
{
    while (budget) {
        ssize_t n = read(c->fd, scratch, sizeof scratch);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return;
        size_t room = c->limit - c->kept;
        size_t keep = (size_t)n < room ? (size_t)n : room;
        memcpy(c->data + c->kept, scratch, keep);
        c->kept += keep;
        c->total += (uint64_t)n;
        budget = budget > (size_t)n ? budget - (size_t)n : 0;
    }
}

static void close_capture(struct capture *c)
{
    close(c->fd);
    munmap(c->data, c->limit + 1);
}

/* ---------- Dọn thư mục chạy giữa hai test ---------- */

static int remove_children(int dir_fd, int depth)
{
    DIR *dir = fdopendir(dir_fd);
    if (!dir) {
        close(dir_fd);
        return -1;
    }
    int failed = 0;
    struct dirent *entry;
    while ((entry = readdir(dir))) {
        const char *name = entry->d_name;
        if (strcmp(name, ".") == 0 || strcmp(name, "..") == 0)
            continue;
        if (unlinkat(dirfd(dir), name, 0) == 0)
            continue;
        fchmodat(dirfd(dir), name, 0700, 0);
        int child = openat(dirfd(dir), name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
        if (child < 0 || depth == 0 || remove_children(child, depth - 1) != 0 ||
            unlinkat(dirfd(dir), name, AT_REMOVEDIR) != 0)
            failed = -1;
    }
    closedir(dir);
    return failed;
}

/* Test sau luôn bắt đầu với thư mục trống. Không xóa nổi thì dời đi và tạo thư mục mới. */
static void reset_run_dir(void)
{
    static int moved;
    char path[64];
    chmod(WORK_DIR, 0700); /* bài nộp có thể đã khóa thư mục này */
    int fd = open(RUN_DIR, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (fd >= 0 && fchmod(fd, 0700) == 0 && remove_children(fd, MAX_DEPTH) == 0)
        return;
    snprintf(path, sizeof path, WORK_DIR "/old-%d", moved++);
    rename(RUN_DIR, path);
    if (mkdir(RUN_DIR, 0700) != 0 && errno != EEXIST)
        die("mkdir " RUN_DIR);
}

/* ---------- Chạy một lệnh ---------- */

static void limit(int resource, rlim_t value)
{
    struct rlimit r = {.rlim_cur = value, .rlim_max = value};
    setrlimit(resource, &r);
}

static _Noreturn void run_child(struct job *job, int in, int out, int err)
{
    /* Khi container hết bộ nhớ, hệ điều hành phải chọn giết bài nộp chứ không phải chương trình này. */
    prctl(PR_SET_DUMPABLE, 1);
    int oom = open("/proc/self/oom_score_adj", O_WRONLY | O_CLOEXEC);
    if (oom < 0 || write(oom, "1000", 4) != 4)
        _exit(126);

    setsid();
    if (dup2(in, STDIN_FILENO) < 0 || dup2(out, STDOUT_FILENO) < 0 || dup2(err, STDERR_FILENO) < 0)
        _exit(126);
    syscall(SYS_close_range, 3U, ~0U, 0U);

    limit(RLIMIT_CORE, 0);
    limit(RLIMIT_FSIZE, MAX_FILE_BYTES);
    limit(RLIMIT_NOFILE, MAX_OPEN_FILES);
    limit(RLIMIT_STACK, (rlim_t)job->stack_kb * 1024);

    if (chdir(job->cwd) == 0)
        execvp(job->argv[0], job->argv);
    dprintf(STDERR_FILENO, "%s: %s\n", job->argv[0], strerror(errno));
    _exit(126);
}

static void parse_job(const char *header, struct job *job)
{
    static char arguments[MAX_ARGS][MAX_LINE];
    int fields = sscanf(header, "EXEC %255s %ld %ld %ld %ld %zu %zu %zu %d", job->cwd, &job->cpu_ms,
                        &job->wall_ms, &job->memory_kb, &job->stack_kb, &job->stdout_limit,
                        &job->stderr_limit, &job->stdin_size, &job->argc);
    if (fields != 9 || job->argc < 1 || job->argc > MAX_ARGS)
        die("bad command: %s", header);
    for (int i = 0; i < job->argc; i++) {
        if (!read_line(arguments[i], sizeof arguments[i]))
            die("missing argument %d", i);
        job->argv[i] = arguments[i];
    }
    job->argv[job->argc] = NULL;
}

static void execute(const char *header)
{
    struct job job = {0};
    parse_job(header, &job);

    /* stdin là một tệp trong bộ nhớ: bài không đọc hết dữ liệu vào thì cũng không ai bị kẹt. */
    int in = memfd_create("stdin", MFD_CLOEXEC);
    if (in < 0)
        die("memfd_create");
    copy_input(in, job.stdin_size);
    lseek(in, 0, SEEK_SET);

    int out[2], err[2];
    if (pipe2(out, O_CLOEXEC) != 0 || pipe2(err, O_CLOEXEC) != 0)
        die("pipe2");
    fcntl(out[0], F_SETPIPE_SZ, PIPE_BYTES);
    fcntl(out[0], F_SETFL, O_NONBLOCK);
    fcntl(err[0], F_SETFL, O_NONBLOCK);
    struct capture captured_out = open_capture(out[0], job.stdout_limit);
    struct capture captured_err = open_capture(err[0], job.stderr_limit);

    long oom_before = oom_kills();
    long container_before = container_kb();
    int64_t started = now_us();
    pid_t pid = fork();
    if (pid < 0)
        die("fork");
    if (pid == 0)
        run_child(&job, in, out[1], err[1]);
    close(in);
    close(out[1]);
    close(err[1]);

    int pid_fd = (int)syscall(SYS_pidfd_open, pid, 0);
    clockid_t cpu_clock;
    if (pid_fd < 0 || clock_getcpuclockid(pid, &cpu_clock) != 0)
        die("cannot watch process");

    const char *reason = NULL;
    int64_t wall;
    long memory_kb = 0;
    for (;;) {
        struct pollfd fds[2] = {{.fd = pid_fd, .events = POLLIN}, {.fd = STDIN_FILENO, .events = POLLIN}};
        poll(fds, 2, TICK_MS);
        wall = now_us() - started;
        /* Worker chỉ gửi lệnh mới sau khi có kết quả: stdin động đậy lúc này nghĩa là Worker đã mất. */
        if (fds[1].revents)
            exit(0);
        if (fds[0].revents)
            break;
        drain(&captured_out, DRAIN_BYTES_PER_TICK);
        drain(&captured_err, DRAIN_BYTES_PER_TICK);
        if (cpu_us(cpu_clock) >= job.cpu_ms * 1000) {
            reason = "cpu";
            break;
        }
        if (wall >= job.wall_ms * 1000) {
            reason = "wall";
            break;
        }
        if (resident_kb(pid) > job.memory_kb) {
            reason = "memory";
            break;
        }
        /* Bài chia ra nhiều tiến trình thì tính tổng. Phải dừng trước khi cả container cạn bộ nhớ: lúc đó hàng chục
         * tiến trình tranh nhau làm hết hạn mức CPU, và chương trình này cũng phải chờ theo hàng chục giây. */
        long kept_kb = (long)((captured_out.kept + captured_err.kept) / 1024);
        long shared_kb = container_kb() - container_before - kept_kb - SHARED_MEMORY_SLACK_KB;
        if (shared_kb > job.memory_kb) {
            reason = "memory";
            memory_kb = shared_kb;
            break;
        }
    }

    /* Giết và thu dọn mọi tiến trình bài nộp đã sinh ra, kể cả những cái nó để chạy ngầm. */
    kill(-1, SIGKILL);
    int status = 0;
    int64_t cpu = 0;
    for (;;) {
        int child_status;
        struct rusage usage;
        pid_t child = wait4(-1, &child_status, 0, &usage);
        if (child < 0 && errno == EINTR)
            continue;
        if (child < 0)
            break;
        cpu += timeval_us(usage.ru_utime) + timeval_us(usage.ru_stime);
        if (usage.ru_maxrss > memory_kb)
            memory_kb = usage.ru_maxrss;
        if (child == pid)
            status = child_status;
    }
    close(pid_fd);
    drain(&captured_out, SIZE_MAX);
    drain(&captured_err, SIZE_MAX);

    if (oom_kills() > oom_before)
        reason = "memory";
    else if (!reason)
        reason = WIFSIGNALED(status) ? "signal" : "exit";

    char reply[256];
    int length = snprintf(reply, sizeof reply, "DONE %s %d %d %lld %lld %ld %zu %llu %zu\n", reason,
                          WIFEXITED(status) ? WEXITSTATUS(status) : -1,
                          WIFSIGNALED(status) ? WTERMSIG(status) : 0, (long long)(cpu / 1000),
                          (long long)(wall / 1000), memory_kb, captured_out.kept,
                          (unsigned long long)captured_out.total, captured_err.kept);
    write_all(STDOUT_FILENO, reply, (size_t)length);
    write_all(STDOUT_FILENO, captured_out.data, captured_out.kept);
    write_all(STDOUT_FILENO, captured_err.data, captured_err.kept);
    close_capture(&captured_out);
    close_capture(&captured_err);
    reset_run_dir();
}

static void store_file(const char *header)
{
    char path[256];
    size_t size;
    if (sscanf(header, "FILE %255s %zu", path, &size) != 2)
        die("bad command: %s", header);
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600);
    if (fd < 0)
        die("open %s", path);
    copy_input(fd, size);
    close(fd);
}

int main(void)
{
    static const char *const dirs[] = {WORK_DIR "/src", WORK_DIR "/bin", RUN_DIR};
    char line[MAX_LINE];

    if (prctl(PR_SET_DUMPABLE, 0) != 0)
        die("prctl");
    umask(077);
    for (size_t i = 0; i < sizeof dirs / sizeof *dirs; i++)
        if (mkdir(dirs[i], 0700) != 0)
            die("mkdir %s", dirs[i]);

    /* Chỗ duy nhất trình biên dịch và bài nộp ghi được tệp tạm. */
    setenv("HOME", RUN_DIR, 1);
    setenv("TMPDIR", RUN_DIR, 1);

    int length = snprintf(line, sizeof line, "READY %d\n", PROTOCOL_VERSION);
    write_all(STDOUT_FILENO, line, (size_t)length);
    while (read_line(line, sizeof line)) {
        if (strncmp(line, "FILE ", 5) == 0)
            store_file(line);
        else if (strncmp(line, "EXEC ", 5) == 0)
            execute(line);
        else
            die("unknown command: %s", line);
    }
    return 0;
}
