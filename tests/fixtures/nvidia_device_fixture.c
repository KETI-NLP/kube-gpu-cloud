/* Fixed inventory transport fixture, not GPU execution or authority. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 3 || strcmp(argv[1], "-q") || strcmp(argv[2], "-x")) return 90;
    if (getenv("GPU_PLATFORM_NATIVE_PRIVATE_TEST")) return 91;
    if (strcmp(getenv("PATH"), "/usr/bin:/bin") || strcmp(getenv("LANG"), "C")) return 92;
    puts("<nvidia_smi_log><attached_gpus>1</attached_gpus><gpu>"
         "<uuid>GPU-00000000-0000-0000-0000-000000000001</uuid>"
         "<minor_number>0</minor_number></gpu></nvidia_smi_log>");
    return 0;
}
