/* Explicit opt-in CPU-only probe: descendants keep the same cgroup, not PGID. */
#include <unistd.h>

int main(void) {
    pid_t child = fork();
    if (child < 0) return 1;
    if (child == 0 && setsid() < 0) return 2;
    for (;;) pause();
}
