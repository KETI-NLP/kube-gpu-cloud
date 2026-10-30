/* Local TEST ELF only: no gRPC, source, native, OS or GPU authority. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <fcntl.h>
#include <linux/if_ether.h>
#include <net/if.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

static void finish(int value) { (void)value; _exit(0); }
static unsigned long expected_caps = 0x203000UL;

static int envelope(void) {
    FILE *status = fopen("/proc/self/status", "r");
    if (!status) return 0;
    char line[256]; unsigned long value; unsigned int fields = 0;
    while (fgets(line, sizeof(line), status)) {
        if (sscanf(line, "CapEff: %lx", &value) == 1 ||
            sscanf(line, "CapPrm: %lx", &value) == 1 ||
            sscanf(line, "CapBnd: %lx", &value) == 1) {
            if (value != expected_caps) { fclose(status); return 0; }
            fields++;
        } else if (sscanf(line, "CapInh: %lx", &value) == 1 ||
                   sscanf(line, "CapAmb: %lx", &value) == 1) {
            if (value != 0) { fclose(status); return 0; }
            fields++;
        } else if (sscanf(line, "NoNewPrivs: %lu", &value) == 1) {
            if (value != 1) { fclose(status); return 0; }
            fields++;
        }
    }
    fclose(status); return fields == 6;
}

static int isolated_network(void) {
    /* Called only AFTER exec inside the disposable TEST user namespace.
       No host netns entry, veth, route, firewall or retained netns mount. */
    if (!envelope() || unshare(CLONE_NEWNET) != 0) return 31;
    int raw = socket(AF_PACKET, SOCK_RAW | SOCK_CLOEXEC, htons(ETH_P_ALL));
    if (raw < 0) return 32;
    close(raw);
    int control = socket(AF_INET, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (control < 0) return 33;
    struct ifreq interface = {0};
    strcpy(interface.ifr_name, "lo");
    if (ioctl(control, SIOCGIFFLAGS, &interface) != 0) return 34;
    interface.ifr_flags |= IFF_UP;
    if (ioctl(control, SIOCSIFFLAGS, &interface) != 0) return 35;
    close(control); return 0;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--TEST-isolated-native-image-network")) {
        expected_caps |= 0x1bUL;
        return isolated_network();
    }
    if (argc == 2 && !strcmp(argv[1], "--TEST-isolated-network"))
        return isolated_network();
    if (argc != 3 || strcmp(argv[1], "--config")) return 11;
    int file = open(argv[2], O_RDONLY);
    char config[65536];
    ssize_t size = read(file, config, sizeof(config) - 1);
    if (size <= 0) return 12;
    config[size] = 0;
    close(file);
    int native_images = strstr(config, "test_native_images_probe = true") != NULL;
    if (native_images) expected_caps |= 0x1bUL;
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
    if (strstr(config, "test_cni_probe = true")) {
        struct stat before, after; int result;
        if (!envelope() || stat("/proc/self/ns/net", &before) != 0) return 17;
        pid_t child = fork();
        if (child < 0) return 18;
        if (!child) {
            execl("/proc/self/exe", "TEST-daemon", native_images ? "--TEST-isolated-native-image-network" : "--TEST-isolated-network", (char *)NULL);
            _exit(19);
        }
        if (waitpid(child, &result, 0) != child || !WIFEXITED(result) || WEXITSTATUS(result)) return 20;
        if (!envelope() || stat("/proc/self/ns/net", &after) != 0 ||
            before.st_dev != after.st_dev || before.st_ino != after.st_ino) return 21;
        printf("{\"test_ready\":true,\"original_creator\":%d,\"ambient_present\":%d,"
               "\"TEST_cni_envelope_and_exec\":true,\"TEST_new_netns_raw_loopback\":true,"
               "\"original_netns_unchanged\":true}\n", getppid(), ambient);
    } else {
        printf("{\"test_ready\":true,\"original_creator\":%d,\"ambient_present\":%d}\n", getppid(), ambient);
    }
    fflush(stdout);
    while (1) pause();
}
