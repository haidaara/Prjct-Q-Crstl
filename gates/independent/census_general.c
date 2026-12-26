/* The census of gates/independent/census_general.py (tilings of a periodic cell found without flips, by filling angles) in C, for cells on which the Python program would run for hours
 * and hold every find in memory.  The same search: the root vertex 0 with index k0 = 1 .. 4, the most covered open vertex next, its first free sector filled with every tile that fits.
 * The same names: every zero-sum shift that brings a vertex of the lowest index to the anchor, faces reduced and sorted, the smallest list wins; k = number of shifts that give it.
 * Nothing of src/ and no flip is used.  A face is packed as five coordinates (7 bits each, + 64) and the two families, so that the order of the numbers is Python's order of the tuples. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define MOST 64
#define FULL 1023
typedef int64_t Pack;
typedef struct { int n[5]; } Vec;

static int W1[5], W2[5], TYPES[5][5], NT, family[10], sign[10];
static Vec at[MOST];                                /* vertices met so far, their packed names, covered sectors */
static Pack name[MOST];
static int cover[MOST], used, count[5][5], placed;
static Pack face[MOST];
static Pack *store; static int32_t *slot; static int *order_k; static long long room, known, mask, finds;

static int div_floor(int a, int b) { int q = a / b; return a % b != 0 && (a < 0) != (b < 0) ? q - 1 : q; }

static Vec red(Vec x) {
    int a = div_floor(x.n[0], W1[0]);
    for (int c = 0; a && c < 5; c++) x.n[c] -= a * W1[c];
    int b = div_floor(x.n[1], W2[1]);
    for (int c = 0; b && c < 5; c++) x.n[c] -= b * W2[c];
    return x;
}

static Pack pack(Vec x) {
    Pack p = 0;
    for (int c = 0; c < 5; c++) { if (x.n[c] < -64 || x.n[c] > 63) abort(); p = p << 7 | (x.n[c] + 64); }
    return p;
}

static Vec unpack(Pack p) { Vec x; for (int c = 4; c >= 0; c--) { x.n[c] = (int)(p & 127) - 64; p >>= 7; } return x; }
static int total(Vec x) { return x.n[0] + x.n[1] + x.n[2] + x.n[3] + x.n[4]; }

static void sort(Pack *f) {
    for (int i = 1; i < NT; i++) { Pack x = f[i]; int j = i; while (j && f[j - 1] > x) { f[j] = f[j - 1]; j--; } f[j] = x; }
}

/* 1 if the state is new; aborts when two roots of one state give different k */
static int keep(const Pack *f, int k) {
    uint64_t h = 0;
    for (int i = 0; i < NT; i++) { h = (h ^ (uint64_t)f[i]) * 0xff51afd7ed558ccdULL; h ^= h >> 32; }
    long long p = (long long)(h & (uint64_t)mask);
    while (slot[p] >= 0) {
        if (!memcmp(store + slot[p] * (long long)NT, f, sizeof(Pack) * NT)) { if (order_k[slot[p]] != k) abort(); return 0; }
        p = (p + 1) & mask;
    }
    if (known == room) return -1;
    slot[p] = (int32_t)known; order_k[known] = k;
    memcpy(store + known * NT, f, sizeof(Pack) * NT);
    known++;
    return 1;
}

static int canonical(void) {
    int low = 99, k = 0;
    Pack best[MOST], one[MOST];
    for (int v = 0; v < used; v++) if (total(at[v]) < low) low = total(at[v]);
    for (int v = 0; v < used; v++) {
        if (total(at[v]) != low) continue;
        int d[5];
        for (int c = 0; c < 5; c++) d[c] = (c ? 0 : low) - at[v].n[c];
        for (int f = 0; f < NT; f++) {
            Vec x = unpack(face[f] >> 6);
            for (int c = 0; c < 5; c++) x.n[c] += d[c];
            one[f] = pack(red(x)) << 6 | (face[f] & 63);
        }
        sort(one);
        int cmp = k ? memcmp(one, best, sizeof(Pack) * NT) : -1;
        if (k && cmp) { cmp = 0; for (int f = 0; f < NT && !cmp; f++) cmp = (one[f] > best[f]) - (one[f] < best[f]); }
        if (cmp < 0) { memcpy(best, one, sizeof(Pack) * NT); k = 1; }
        else if (cmp == 0) k++;
    }
    return keep(best, k) >= 0;
}

static int rec(void) {
    int best = -1, most = -1;
    if (placed == NT) {
        for (int v = 0; v < used; v++) if (cover[v] != FULL) return 1;
        int numbers[5][5];
        memset(numbers, 0, sizeof numbers);
        for (int f = 0; f < NT; f++) numbers[face[f] >> 3 & 7][face[f] & 7]++;
        if (memcmp(numbers, TYPES, sizeof numbers) || used != NT) abort();
        finds++;
        return canonical();
    }
    for (int v = 0; v < used; v++) {
        int c = __builtin_popcount(cover[v]);
        if (cover[v] != FULL && c > most) { most = c; best = v; }
    }
    if (best < 0) return 1;
    int m = cover[best], first[16], width[16], options = 0;
    Vec here = at[best];
    if (!m) { for (int o = 0; o < 4; o++) for (int w = o + 1; w < 5; w++) { first[options] = (10 - o) % 10; width[options++] = w; } }
    else {
        int d = 0;
        while ((m >> d & 1) || !(m >> (d + 9) % 10 & 1)) d++;
        for (int w = 1; w < 5; w++) { first[options] = d; width[options++] = w; }
    }
    for (int o = 0; o < options; o++) {
        int d1 = first[o], d2 = (first[o] + width[o]) % 10, fa = family[d1], fb = family[d2];
        if (fa == fb) continue;
        int i = fa < fb ? fa : fb, j = fa < fb ? fb : fa;
        if (count[i][j] >= TYPES[i][j]) continue;
        Vec base = here;
        if (sign[d1] < 0) base.n[fa]--;
        if (sign[d2] < 0) base.n[fb]--;
        if (total(base) < 1 || total(base) > 2) continue;
        base = red(base);
        Pack key = pack(base) << 6 | i << 3 | j;
        int fits = 1;
        for (int f = 0; f < placed; f++) if (face[f] == key) { fits = 0; break; }
        if (!fits) continue;
        Vec corner[4]; Pack its[4]; int sectors[4], different = 0;
        for (int c = 0; c < 4 && fits; c++) {
            int si = c & 1, sj = c >> 1;
            Vec x = base;
            x.n[i] += si; x.n[j] += sj;
            int a = (10 - 2 * i + 5 * si) % 10, b = (10 - 2 * j + 5 * sj) % 10, w = (b - a + 10) % 10, start = a, bits = 0;
            if (w > 4) { start = b; w = 10 - w; }
            for (int s = 0; s < w; s++) bits |= 1 << (start + s) % 10;
            x = red(x);
            Pack p = pack(x);
            int q = 0;
            while (q < different && its[q] != p) q++;
            if (q == different) { corner[q] = x; its[q] = p; sectors[q] = 0; different++; }
            if (sectors[q] & bits) fits = 0;
            sectors[q] |= bits;
        }
        int where[4], old = used;
        for (int c = 0; c < different && fits; c++) {
            where[c] = 0;
            while (where[c] < old && name[where[c]] != its[c]) where[c]++;
            if (where[c] < old && (cover[where[c]] & sectors[c])) fits = 0;
        }
        if (!fits) continue;
        for (int c = 0; c < different; c++) {
            if (where[c] == old) { if (used == MOST) abort(); where[c] = used; at[used] = corner[c]; name[used] = its[c]; cover[used++] = 0; }
            cover[where[c]] |= sectors[c];
        }
        face[placed++] = key; count[i][j]++;
        int go = rec();
        count[i][j]--; placed--;
        for (int c = 0; c < different; c++) cover[where[c]] &= ~sectors[c];
        used = old;
        if (!go) return 0;
    }
    return 1;
}

/* Tilings with periods given by the reduced pair w1, w2 (as setup() of the Python program makes them) and ``types`` tiles per pair of families, 5 x 5.  Writes up to ``most`` states of
 * ``tiles`` packed faces and their k.  Returns the number of states, or -1 if there are more; *all = finds over all roots. */
long long census(const int *w1, const int *w2, const int *types, int tiles, long long most, int64_t *out, int32_t *k, long long *all) {
    long long size = 1;
    memcpy(W1, w1, sizeof W1); memcpy(W2, w2, sizeof W2); memcpy(TYPES, types, sizeof TYPES);
    NT = tiles; if (NT > MOST) abort();
    for (int f = 0; f < 5; f++) for (int s = 0; s < 2; s++) { int d = (10 - 2 * f + 5 * s) % 10; family[d] = f; sign[d] = s ? -1 : 1; }
    while (size < 2 * most) size *= 2;
    mask = size - 1; room = most; known = finds = 0; store = out; order_k = k;
    slot = malloc(sizeof(int32_t) * size);
    if (!slot) abort();
    memset(slot, -1, sizeof(int32_t) * size);
    int whole = 1;
    for (int k0 = 1; k0 < 5 && whole; k0++) {
        Vec root = {{k0, 0, 0, 0, 0}};
        memset(count, 0, sizeof count);
        at[0] = red(root); name[0] = pack(at[0]); cover[0] = 0; used = 1; placed = 0;
        whole = rec();
    }
    free(slot);
    *all = finds;
    return whole ? known : -1;
}
