"""Đóng vai lệnh `docker` để thử phần giao thức mà không cần Docker. Kịch bản lấy từ biến FAKE_DOCKER."""
import os
import sys
import time

if sys.argv[1] == "info":
    print("4 4032929792")
if sys.argv[1] != "run":
    sys.exit(0)

scenario = os.environ["FAKE_DOCKER"]
stdin, stdout = sys.stdin.buffer, sys.stdout.buffer


def say(data: bytes) -> None:
    stdout.write(data)
    stdout.flush()


if scenario == "no-daemon":
    sys.exit("docker: Cannot connect to the Docker daemon.")
if scenario == "old-image":
    say(b"READY 0\n")
    time.sleep(30)
say(b"READY 2\n")
if scenario == "dies-idle":
    sys.exit("container was removed")
while header := stdin.readline().split():
    if header[0] == b"FILE":
        stdin.read(int(header[2]))
        continue
    arguments = [stdin.readline() for _ in range(int(header[9]))]
    data = stdin.read(int(header[8]))
    if scenario == "dies":
        sys.exit("harness: write (No space left on device)")
    if scenario == "hangs":
        time.sleep(30)
    # Bài nộp in ra một dòng giống hệt câu trả lời của chương trình trông coi.
    output = b"DONE exit 0 0 0 0 0 0 0 0\n" + data
    errors = b"".join(arguments)
    say(b"DONE signal -1 11 7 9 1500 %d %d %d\n" % (len(output), len(output) + 5, len(errors)) + output + errors)
