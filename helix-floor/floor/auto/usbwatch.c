/* A flight recorder for the Pi's USB: keeps the last seconds of the bus the Floor is on, and writes them to a pcap file
 * when the Floor stalls (a control request unanswered for 0.5 s) or on SIGUSR1 (a click found by audio_check.py).
 *
 *   gcc -O2 -o usbwatch usbwatch.c
 *   sudo modprobe usbmon
 *   sudo ./usbwatch BUS DEV OUTDIR [ring MB, default 200]      BUS / DEV: the Floor's (/sys/bus/usb/devices/..., 0e41:4248)
 *
 * It only listens (usbmon copies what the kernel's USB layer submits and gets back); nothing is sent to any device. The
 * Floor's traffic is kept whole; other devices' audio only as headers and packet lists. The files are pcap, link type 220
 * (USB with Linux header, padded): Wireshark, or usb_stall.py.
 *
 * stdout, one line each: every stall's begin and end, each dump, USB errors (once a second, summed), lost events.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <poll.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

struct pkt {
    uint64_t id; uint8_t type, xfer, ep, dev; uint16_t bus; char fsetup, fdata;
    int64_t sec; int32_t usec; int32_t status; uint32_t length, cap;
    union { uint8_t setup[8]; struct { int32_t errs, ndesc; } iso; } s;
    int32_t interval, start_frame; uint32_t flags, ndesc;
};
struct isod { int32_t status; uint32_t off, len, pad; };
struct get { struct pkt *hdr; void *data; size_t alloc; };
struct stats { uint32_t queued, dropped; };
#define IOCG_STATS _IOR(0x92, 3, struct stats)
#define IOCT_RING _IO(0x92, 4)
#define IOCX_GETX _IOW(0x92, 10, struct get)

static uint8_t *ring;
static size_t size, head, tail;                 /* records [u32 n][n bytes]; head = next write, tail = oldest */
static uint64_t used;
static volatile sig_atomic_t want_dump, quit;
static void on_sig(int s) { if (s == SIGUSR1) want_dump = 1; else quit = 1; }

static void put(const void *p, size_t n) {
    size_t a = size - head < n ? size - head : n;
    memcpy(ring + head, p, a); memcpy(ring, (const uint8_t *)p + a, n - a); head = (head + n) % size;
}
static void get(size_t at, void *p, size_t n) {
    size_t a = size - at < n ? size - at : n;
    memcpy(p, ring + at, a); memcpy((uint8_t *)p + a, ring, n - a);
}
static void keep(const struct pkt *h, const void *data, uint32_t n) {
    uint32_t rec = sizeof *h + n, old;
    while (used + rec + 4 > size) { get(tail, &old, 4); tail = (tail + 4 + old) % size; used -= 4 + old; }
    put(&rec, 4); put(h, sizeof *h); put(data, n); used += 4 + rec;
}
static const char *stamp(char *b, int64_t sec, int usec) {
    time_t t = sec; struct tm m; localtime_r(&t, &m); size_t n = strftime(b, 40, "%H:%M:%S", &m); sprintf(b + n, ".%06d", usec);
    return b;
}
static void dump(const char *dir, const char *why) {
    static int no; if (no >= 12) return;        /* (200 MB each: the Pi's card) */
    char path[400], day[40]; time_t t = time(NULL); struct tm m; localtime_r(&t, &m);
    strftime(day, sizeof day, "%Y%m%d-%H%M%S", &m); snprintf(path, sizeof path, "%s/usb-%s-%s-%d.pcap", dir, day, why, ++no);
    printf("DUMP %s (%.0f MB)\n", path, used / 1e6); fflush(stdout);
    if (fork()) return;                         /* the child has a copy of the ring; the parent goes on listening */
    struct sched_param sp = {0}; sched_setscheduler(0, SCHED_OTHER, &sp); if (nice(10)) {}
    FILE *f = fopen(path, "wb"); if (!f) _exit(1);
    uint32_t gh[6] = {0xa1b2c3d4, 2 | 4 << 16, 0, 0, 1 << 20, 220}; fwrite(gh, 4, 6, f);
    static uint8_t b[1 << 21];
    for (uint64_t left = used; left;) {
        uint32_t n; get(tail, &n, 4); get((tail + 4) % size, b, n); tail = (tail + 4 + n) % size; left -= 4 + n;
        struct pkt *h = (void *)b; uint32_t rh[4] = {h->sec, h->usec, n, sizeof *h + h->cap};
        fwrite(rh, 4, 4, f); fwrite(b, 1, n, f);
    }
    fclose(f); if (chmod(path, 0644)) {} _exit(0);
}


int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "usbwatch BUS DEV OUTDIR [MB]\n"); return 2; }
    int bus = atoi(argv[1]), dev = atoi(argv[2]); char name[40], b1[40]; snprintf(name, sizeof name, "/dev/usbmon%d", bus);
    size = (argc > 4 ? atoi(argv[4]) : 200) * 1000000ull;
    ring = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_POPULATE, -1, 0);
    if (ring == MAP_FAILED) { perror("ring"); return 1; }
    int fd = open(name, O_RDONLY | O_NONBLOCK); if (fd < 0) { perror(name); return 1; }
    if (ioctl(fd, IOCT_RING, 1200 * 1024)) perror("ring size (goes on with the default)");
    struct sigaction sa = {.sa_handler = on_sig}; sigaction(SIGUSR1, &sa, 0); sigaction(SIGTERM, &sa, 0); sigaction(SIGINT, &sa, 0);
    struct sigaction ch = {.sa_handler = SIG_IGN}; sigaction(SIGCHLD, &ch, 0);
    struct sched_param sp = {.sched_priority = 5}; if (sched_setscheduler(0, SCHED_FIFO, &sp)) perror("priority (goes on)");
    static uint8_t data[1 << 20]; struct pkt h; struct get g = {&h, data, sizeof data};
    uint64_t ctl_id = 0; double ctl_t = 0, dump_at = 0, last = 0; int stalled = 0; uint8_t setup[8] = {0};
    long errs[128] = {0}, n = 0; struct stats st;
    printf("listening on bus %d, Floor = device %d, ring %zu MB\n", bus, dev, size / 1000000); fflush(stdout);
    while (!quit) {
        struct timespec ts; int r = ioctl(fd, IOCX_GETX, &g);
        clock_gettime(CLOCK_REALTIME, &ts); double now = ts.tv_sec + ts.tv_nsec / 1e9;
        if (r == 0) {
            n++;
            uint32_t k = h.cap > sizeof data ? sizeof data : h.cap;
            if (h.xfer == 0) {
                struct isod *d = (void *)data; uint32_t dn = h.ndesc * sizeof *d <= k ? h.ndesc : 0;
                if (h.type == 'C') for (uint32_t i = 0; i < dn; i++) errs[h.dev & 127] += d[i].status != 0 && h.status == 0;
                if (h.dev != dev) k = dn * sizeof *d;
            }
            keep(&h, data, k);
            if (h.dev == dev && h.xfer == 2) {
                if (h.type == 'S') { ctl_id = h.id; ctl_t = h.sec + h.usec / 1e6; memcpy(setup, h.s.setup, 8); }
                else if (h.id == ctl_id) {
                    double took = h.sec + h.usec / 1e6 - ctl_t; ctl_id = 0;
                    if (took > .1) { printf("%s control request %02x %02x %02x%02x %02x%02x %02x%02x ended after %.3f s, status %d\n",
                        stamp(b1, h.sec, h.usec), setup[0], setup[1], setup[3], setup[2], setup[5], setup[4], setup[7], setup[6], took, h.status);
                        fflush(stdout); }
                    if (stalled) { stalled = 0; dump_at = now + 4; }
                }
            }
        } else if (errno == EAGAIN || errno == EINTR) {
            struct pollfd p = {fd, POLLIN, 0}; poll(&p, 1, 20);
        } else { perror("usbmon"); break; }
        if (ctl_id && !stalled && now - ctl_t > .5) { stalled = 1; printf("%s STALL: no answer to a control request for 0.5 s\n",
            stamp(b1, ts.tv_sec, ts.tv_nsec / 1000)); fflush(stdout); }
        if (dump_at && now > dump_at) { dump_at = 0; dump(argv[3], "stall"); }
        if (want_dump) { want_dump = 0; dump(argv[3], "asked"); }
        if (now - last > 1) {
            last = now;
            for (int i = 0; i < 128; i++) if (errs[i]) { printf("%s device %d: %ld audio packets with an error\n",
                stamp(b1, ts.tv_sec, ts.tv_nsec / 1000), i, errs[i]); errs[i] = 0; fflush(stdout); }
            if (!ioctl(fd, IOCG_STATS, &st) && st.dropped) { printf("%s lost %u events (the reader was too slow)\n",
                stamp(b1, ts.tv_sec, ts.tv_nsec / 1000), st.dropped); fflush(stdout); }
        }
    }
    printf("ended, %ld events\n", n); return 0;
}
