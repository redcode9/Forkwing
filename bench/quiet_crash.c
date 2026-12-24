/* A crashed Qt test opens "Python quit unexpectedly" on macOS. This ends the process instead, with the exit
   status that a shell shows for the same signal. It changes only pytest processes that load it: some tests crash
   a child process on purpose and want to see the signal. */
#include <crt_externs.h>
#include <signal.h>
#include <string.h>
#include <unistd.h>

static void leave(int number) {
    char text[] = "Fatal signal 00 in a test process\n";
    text[13] = '0' + number / 10;
    text[14] = '0' + number % 10;
    (void)!write(2, text, sizeof text - 1);
    _exit(128 + number);
}

__attribute__((constructor)) static void start(void) {
    int pytest = 0;
    for (int i = 1; i < *_NSGetArgc() && i < 4; i++) {
        const char *word = (*_NSGetArgv())[i], *name = strrchr(word, '/');
        name = name ? name + 1 : word;
        pytest |= !strcmp(name, "pytest") || !strcmp(name, "py.test");
    }
    if (!pytest) return;
    static char stack[65536];
    stack_t other = {.ss_sp = stack, .ss_size = sizeof stack};
    sigaltstack(&other, 0); /* also works after a stack overflow */
    int numbers[] = {SIGILL, SIGTRAP, SIGABRT, SIGFPE, SIGBUS, SIGSEGV};
    for (unsigned i = 0; i < sizeof numbers / sizeof *numbers; i++) {
        struct sigaction action = {.sa_handler = leave, .sa_flags = SA_ONSTACK};
        sigaction(numbers[i], &action, 0);
    }
}
