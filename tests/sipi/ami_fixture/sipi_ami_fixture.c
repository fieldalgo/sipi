/* Copyright 2026 Yongha Kim (FieldAlgo)
 * SPDX-License-Identifier: Apache-2.0
 *
 * A small IBIS-AMI test model for SIPI's AMI_Init runner (tests only).
 *
 * It is compiled by tests/sipi/test_ibis_ami_run.py into a temporary folder;
 * no binary is committed. The "mode" parameter selects the behaviour:
 *   fir      3-tap FIR (tap_m1, tap_0, tap_p1) with taps one symbol apart,
 *            applied as circular shifts within every column, the same
 *            definition as sipi.eye_diagram.tx_ffe with main = 1.
 *   crash    writes through a null pointer.
 *   hang     never returns; it first writes its process id to the file named
 *            by the pid_file parameter, when one is given.
 *   fail     returns 0 with a message.
 *   big_msg  returns a 2 MiB message.
 *   big_out  returns a 2 MiB AMI_parameters_out.
 *   exit_crash  works as fir, then aborts when the process exits, after
 *            AMI_Close (an exit-time crash, as during library unloading).
 *   chatter  works as fir and first writes 8 MiB to stdout and stderr.
 *   adapt    chooses its equalizer from the impulse it receives: with c0 the
 *            first column, p the first index of max |c0| and s =
 *            adapt_offset_ui symbols in samples (default 1),
 *            k = -c0[(p+s) mod rows]/c0[p]; every column cj becomes
 *            cj + k*roll(cj, s) (circular), which zeroes that post-cursor of c0.
 *            AMI_parameters_out also reports adapt_k.
 * AMI_parameters_out reports input_area, the sum of the column-0 samples the
 * model received times sample_interval. AMI_Close appends one line to the
 * file named by the close_log parameter, when one is given.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <process.h>
#define EXPORT __declspec(dllexport)
#define PROCESS_ID _getpid
#else
#include <unistd.h>
#define EXPORT __attribute__((visibility("default")))
#define PROCESS_ID getpid
#endif

#define BIG (2u * 1024u * 1024u)

typedef struct {
    int exit_crash;
    char *message;
    char *parameters_out;
    char close_log[1024];
} fixture_state;

/* The text after "(name " in the parameter string, or NULL. */
static const char *find_value(const char *text, const char *name) {
    char key[64];
    const char *at;
    snprintf(key, sizeof key, "(%s ", name);
    at = text ? strstr(text, key) : NULL;
    return at ? at + strlen(key) : NULL;
}

static double number_value(const char *text, const char *name, double fallback) {
    const char *at = find_value(text, name);
    return at ? strtod(at, NULL) : fallback;
}

/* Copies a double-quoted value into out; returns 1 when found. */
static int string_value(const char *text, const char *name, char *out, size_t size) {
    const char *at = find_value(text, name);
    const char *end;
    size_t n;
    if (!at || *at != '"') return 0;
    at++;
    end = strchr(at, '"');
    if (!end) return 0;
    n = (size_t)(end - at);
    if (n >= size) n = size - 1;
    memcpy(out, at, n);
    out[n] = '\0';
    return 1;
}

static void crash_at_exit(void) {
    abort();
}

static char *filled(char c) {
    char *text = (char *)malloc(BIG + 1);
    if (text) {
        memset(text, c, BIG);
        text[BIG] = '\0';
    }
    return text;
}

EXPORT long AMI_Init(double *impulse_matrix, long number_of_rows, long aggressors, double sample_interval,
                     double symbol_time, char *AMI_parameters_in, char **AMI_parameters_out,
                     void **AMI_memory_handle, char **msg) {
    fixture_state *state = (fixture_state *)calloc(1, sizeof *state);
    char mode[32] = "fir";
    double taps[3], area = 0.0, k = 0.0;
    long spui, rows = number_of_rows, columns = aggressors + 1, r, c;
    if (!state) return 0;
    *AMI_memory_handle = state;
    string_value(AMI_parameters_in, "mode", mode, sizeof mode);
    string_value(AMI_parameters_in, "close_log", state->close_log, sizeof state->close_log);
    for (r = 0; r < rows; r++) area += impulse_matrix[r];
    area *= sample_interval;

    if (strcmp(mode, "crash") == 0) {
        volatile int *nowhere = NULL;
        *nowhere = 1;
    }
    if (strcmp(mode, "hang") == 0) {
        volatile unsigned long spin = 0;
        char pid_file[1024] = "";
        if (string_value(AMI_parameters_in, "pid_file", pid_file, sizeof pid_file) && pid_file[0]) {
            FILE *out = fopen(pid_file, "w");
            if (out) {
                fprintf(out, "%ld\n", (long)PROCESS_ID());
                fclose(out);
            }
        }
        for (;;) spin++;
    }
    if (strcmp(mode, "fail") == 0) {
        state->message = (char *)malloc(64);
        if (state->message) strcpy(state->message, "fixture failure requested");
        *msg = state->message;
        return 0;
    }
    if (strcmp(mode, "big_msg") == 0) {
        state->message = filled('m');
        *msg = state->message;
        return 1;
    }
    if (strcmp(mode, "big_out") == 0) {
        state->parameters_out = filled('o');
        *AMI_parameters_out = state->parameters_out;
        return 1;
    }

    if (strcmp(mode, "exit_crash") == 0) state->exit_crash = 1;
    if (strcmp(mode, "chatter") == 0) {
        static char line[1025];
        int k;
        memset(line, 'c', 1024);
        line[1024] = '\0';
        for (k = 0; k < 8 * 1024; k++) {
            fputs(line, stdout);
            fputs(line, stderr);
        }
        fflush(stdout);
        fflush(stderr);
    }
    taps[0] = number_value(AMI_parameters_in, "tap_m1", 0.0);
    taps[1] = number_value(AMI_parameters_in, "tap_0", 1.0);
    taps[2] = number_value(AMI_parameters_in, "tap_p1", 0.0);
    spui = (long)floor(symbol_time / sample_interval + 0.5);
    if (strcmp(mode, "adapt") == 0) {
        long peak = 0, offset = (long)number_value(AMI_parameters_in, "adapt_offset_ui", 1.0);
        if (offset < 1) return 0;
        spui *= offset;
        for (r = 1; r < rows; r++)
            if (fabs(impulse_matrix[r]) > fabs(impulse_matrix[peak])) peak = r;
        if (impulse_matrix[peak] == 0.0) return 0;
        k = -impulse_matrix[(peak + spui) % rows] / impulse_matrix[peak];
        taps[0] = 0.0;
        taps[1] = 1.0;
        taps[2] = k;
    }
    {
        double *copy = (double *)malloc((size_t)rows * sizeof *copy);
        if (!copy) return 0;
        for (c = 0; c < columns; c++) {
            double *column = impulse_matrix + c * rows;
            memcpy(copy, column, (size_t)rows * sizeof *copy);
            for (r = 0; r < rows; r++) {
                long ahead = (r + spui) % rows, behind = ((r - spui) % rows + rows) % rows;
                column[r] = taps[0] * copy[ahead] + taps[1] * copy[r] + taps[2] * copy[behind];
            }
        }
        free(copy);
    }
    state->parameters_out = (char *)malloc(128);
    if (state->parameters_out) {
        if (strcmp(mode, "adapt") == 0)
            snprintf(state->parameters_out, 128, "(sipi_fixture (input_area %.17g) (adapt_k %.17g))", area, k);
        else
            snprintf(state->parameters_out, 128, "(sipi_fixture (input_area %.17g))", area);
        *AMI_parameters_out = state->parameters_out;
    }
    state->message = (char *)malloc(64);
    if (state->message) {
        strcpy(state->message, "sipi fixture fir");
        *msg = state->message;
    }
    return 1;
}

EXPORT long AMI_Close(void *AMI_memory) {
    fixture_state *state = (fixture_state *)AMI_memory;
    if (!state) return 1;
    if (state->close_log[0]) {
        FILE *log = fopen(state->close_log, "a");
        if (log) {
            fputs("AMI_Close\n", log);
            fclose(log);
        }
    }
    if (state->exit_crash) atexit(crash_at_exit);
    free(state->message);
    free(state->parameters_out);
    free(state);
    return 1;
}
