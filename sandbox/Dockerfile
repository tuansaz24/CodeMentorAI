# Ba image chấm bài, mỗi image chỉ mang đúng bộ công cụ của ngôn ngữ đó.
# Dựng cả ba: docker compose --profile sandbox build

FROM debian:trixie-slim AS harness
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
COPY harness/harness.c /src/harness.c
RUN gcc -std=gnu17 -O2 -Wall -Wextra -Werror -static -o /harness /src/harness.c

# Trong lúc chấm, hệ thống tệp chỉ đọc; nơi duy nhất ghi được là /work (tmpfs do Worker gắn vào).
FROM debian:trixie-slim AS base
RUN install -d -o 10001 -g 10001 /work
ENV LANG=C.UTF-8
ENTRYPOINT ["/usr/local/bin/harness"]

FROM base AS cpp
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc g++ libc6-dev \
    && rm -rf /var/lib/apt/lists/*
# Dịch sẵn <bits/stdc++.h>, thư viện nặng nhất mà sinh viên hay dùng. g++ chỉ nhận tệp này khi các cờ giống hệt
# lệnh biên dịch trong languages.py.
RUN header="/usr/include/$(g++ -dumpmachine)/c++/$(g++ -dumpversion)/bits/stdc++.h" \
    && g++ -O2 -std=gnu++17 -x c++-header -o "$header.gch" "$header"
COPY --from=harness /harness /usr/local/bin/harness
USER 10001:10001

FROM base AS python
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*
# Cùng một bài nộp phải cho cùng một kết quả: cố định thứ tự duyệt set và dict khóa chuỗi.
ENV PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
COPY --from=harness /harness /usr/local/bin/harness
USER 10001:10001

FROM base AS java
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-21-jdk-headless \
    && rm -rf /var/lib/apt/lists/*
# Lưu sẵn các lớp mà javac dùng, để lần dịch thật khỏi nạp lại từ đầu.
COPY harness/Warmup.java /tmp/Warmup.java
RUN javac -J-XX:ArchiveClassesAtExit=/opt/javac.jsa -J-XX:+UseSerialGC -J-XX:TieredStopAtLevel=1 \
        -proc:none -encoding UTF-8 -d /tmp/warmup /tmp/Warmup.java \
    && chmod 644 /opt/javac.jsa \
    && rm -r /tmp/warmup /tmp/Warmup.java
COPY --from=harness /harness /usr/local/bin/harness
USER 10001:10001
