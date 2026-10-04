/* Actual ELF stdio/PID/flags fixture, NOT runc/CRI/GPU allocation authority. */
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 6 || strcmp(argv[1], "--root") ||
        strncmp(argv[2], "/proc/self/fd/", 14)) return 90;
    int root = atoi(argv[2] + 14);
    int log = openat(root, "calls", O_WRONLY | O_CREAT | O_APPEND, 0600);
    if (log < 0) return 91;
    const int term = !strcmp(argv[3], "kill") && !strcmp(argv[argc-1], "TERM");
    dprintf(log, "%s\n", term ? "terminate" : argv[3]); close(log);
    if (getenv("GPU_PLATFORM_NATIVE_PRIVATE_TEST") ||
        strcmp(getenv("PATH"), "/usr/bin:/bin") || strcmp(getenv("LANG"), "C")) return 92;
    char mode[20] = {0};
    int behavior = openat(root, "behavior", O_RDONLY);
    if (behavior >= 0) { ssize_t n = read(behavior, mode, sizeof(mode) - 1); (void)n; close(behavior); }
    if (!strcmp(mode, "sleep")) sleep(2);
    if (!strcmp(mode, "signal")) raise(SIGTERM);
    if (!strcmp(mode, "exit7")) return 7;
    int index = 4;
    if (!strcmp(argv[3], "create")) {
        if (argc < 10 || strcmp(argv[index++], "--bundle") ||
            strncmp(argv[index], "/proc/self/fd/", 14)) return 93;
        int bundle = atoi(argv[index++] + 14);
        if (strcmp(argv[index++], "--pid-file")) return 94;
        char pid_path[80];
        snprintf(pid_path, sizeof(pid_path), "/proc/self/fd/%d/init.pid", bundle);
        if (strcmp(argv[index++], pid_path)) return 95;
        if (index < argc && !strcmp(argv[index], "--no-new-keyring")) index++;
        if (index < argc && !strcmp(argv[index], "--no-pivot")) index++;
        int config = openat(bundle, "config.json", O_RDONLY | O_NOFOLLOW);
        if (config < 0) return 96;
        close(config);
        if (strcmp(mode, "nopid")) {
            int pid = openat(bundle, "init.pid", O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
            if (pid < 0) return 97;
            const char *value = !strcmp(mode, "badpid") ? "0\n" : "12345\n";
            if (write(pid, value, strlen(value)) != (ssize_t)strlen(value)) return 98;
            close(pid);
        }
        if (!strcmp(mode, "echo")) {
            char data[64]; ssize_t n = read(0, data, sizeof(data));
            if (n < 0 || write(1, data, (size_t)n) != n) return 99;
            fputs("fixture-user-stderr", stderr);
        }
    } else {
        if (!strcmp(argv[3], "delete") && !strcmp(argv[index], "--force")) index++;
        if (!strcmp(argv[3], "kill") && !strcmp(argv[index], "--all")) index++;
    }
    if (index + 2 > argc || strcmp(argv[index++], "--")) return 100;
    if (strlen(argv[index]) != 64 || strspn(argv[index], "0123456789abcdef") != 64) return 101;
    index++;
    if (!strcmp(argv[3], "kill")) {
        if (index >= argc || (strcmp(argv[index], "KILL") && strcmp(argv[index], "TERM"))) return 102;
        index++;
    }
    if (index != argc) return 103;
    if (!strcmp(argv[3], "state")) {
        int state = openat(root, "state-output", O_RDONLY | O_NOFOLLOW);
        if (state < 0) return 104;
        char data[4096]; ssize_t n;
        while ((n = read(state, data, sizeof(data))) > 0)
            if (write(1, data, (size_t)n) != n) return 105;
        close(state);
    }
    return 0;
}
