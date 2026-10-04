/* Native CPU transport fixture, not a container/runtime/GPU authority. */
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
    dprintf(log, "%s\n", argv[3]);
    close(log);
    if (getenv("GPU_PLATFORM_NATIVE_PRIVATE_TEST")) return 92;
    if (strcmp(getenv("PATH"), "/usr/bin:/bin") || strcmp(getenv("LANG"), "C")) return 93;
    int id_index = 5;
    if (!strcmp(argv[3], "create")) {
        if (argc != 8 || strcmp(argv[4], "--bundle") ||
            strncmp(argv[5], "/proc/self/fd/", 14) || strcmp(argv[6], "--")) return 94;
        int config = openat(atoi(argv[5] + 14), "config.json", O_RDONLY);
        if (config < 0) return 95;
        close(config);
        id_index = 7;
    } else if (!strcmp(argv[3], "kill")) {
        if (argc != 7 || strcmp(argv[4], "--") || (strcmp(argv[6], "KILL") && strcmp(argv[6], "TERM"))) return 96;
    } else if (argc != 6 || strcmp(argv[4], "--")) return 97;
    if (strlen(argv[id_index]) != 64 || strspn(argv[id_index], "0123456789abcdef") != 64) return 98;
    char mode[20] = {0};
    int behavior = openat(root, "behavior", O_RDONLY);
    if (behavior >= 0) { read(behavior, mode, sizeof(mode) - 1); close(behavior); }
    if (!strcmp(mode, "sleep")) sleep(2);
    if (!strcmp(mode, "signal")) raise(SIGTERM);
    /* These never reach the caller or a public exception/result. */
    int state = !strcmp(argv[3], "state") ? openat(root, "state-output", O_RDONLY) : -1;
    if (state >= 0) {
        char buffer[4096];
        ssize_t size;
        while ((size = read(state, buffer, sizeof(buffer))) > 0)
            if (write(STDOUT_FILENO, buffer, (size_t)size) != size) return 99;
        close(state);
    } else puts("fixture-private-native-output");
    fputs("fixture-private-native-error", stderr);
    return !strcmp(mode, "exit7") ? 7 : 0;
}
