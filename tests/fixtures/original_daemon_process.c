/* Local TEST ELF only: no gRPC, source, native, OS or GPU authority. */
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void finish(int value) { (void)value; _exit(0); }

int main(int argc, char **argv) {
    if (argc != 3 || strcmp(argv[1], "--config")) return 11;
    int file = open(argv[2], O_RDONLY);
    char config[65536];
    ssize_t size = read(file, config, sizeof(config) - 1);
    if (size <= 0) return 12;
    config[size] = 0;
    close(file);
    const char *creator = getenv("GPU_PLATFORM_ORIGINAL_CREATOR_PIDFD");
    if (!creator) return 13;
    char path[128], info[4096];
    snprintf(path, sizeof(path), "/proc/self/fdinfo/%s", creator);
    file = open(path, O_RDONLY);
    size = read(file, info, sizeof(info) - 1);
    if (size <= 0) return 14;
    info[size] = 0;
    close(file);
    char *pid = strstr(info, "Pid:\t");
    if (!pid || atoi(pid + 5) != getppid()) return 15;
    if (strstr(config, "test_exit = true")) return 16;
    if (strstr(config, "test_ignore_term = true")) signal(SIGTERM, SIG_IGN);
    else signal(SIGTERM, finish);
    int ambient = getenv("TEST_SENSITIVE_AMBIENT_VALUE") != NULL;
    printf("{\"test_ready\":true,\"original_creator\":%d,\"ambient_present\":%d}\n", getppid(), ambient);
    fflush(stdout);
    while (1) pause();
}
