/* M7: the four-level model with open edges (rim, pore walls) and pinned tiles, compiled.
 *
 * Same model and same vertex graph as kernel.c (M5), with three additions.
 *
 * 1. Tiles are stored.  kernel.c could assume that two neighbouring edges at a vertex bound
 *    a tile, because a periodic cell has no hole.  Here every vertex carries ten bits:
 *    bit d of sect[v] says that the sector from the edge in direction d, turning towards
 *    larger d, up to the next edge at v is the corner of a tile.  A missing bit is a pore
 *    or the outside.
 * 2. Open edges cost nothing (M3): an edge is counted only when a tile lies on both sides.
 *    A vertex is the centre of a hexagon only if it has three edges and three tile corners.
 * 3. Pinned tiles: frozen[v] is 1 for every corner of a pinned tile.  A flip moves the three
 *    tiles at its centre, so it is refused exactly when the centre is such a corner.
 *
 * Two forms of the same dynamics (uniform pick of a vertex, Metropolis or any acceptance
 * table; Tang and Jaric 1990, Eq. 6.1):
 *    qc7_run_plain   one attempt after another, the streams used as in kernel.c, so that on
 *                    a periodic cell without obstacle it repeats qc_run_general move for move;
 *    qc7_run         rejection-free (Bortz, Kalos and Lebowitz 1975): every step is a flip,
 *                    and the number of attempts it stands for is drawn from the geometric
 *                    law, so the clock has exactly the law of the plain run (M4).
 *
 * The rejection-free form keeps, for every class (zone of the vertex, energy change of its
 * flip), the list of vertices in it.  After a flip only the centre, the six outline vertices
 * and the neighbours of those can change class (the energy change of a flip reads the edges
 * of its own hexagon and the tiles beside them); qc7_check recomputes every class from
 * nothing and is run in the tests and at the end of every production run.
 */
#include <math.h>
#include <stdint.h>

#define OPP(d) (((d) + 5) % 10)
#define NDELTA 25
#define DMAX 12

static inline uint64_t rotl(const uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }

static inline uint64_t next(uint64_t *s) {            /* xoshiro256** as in kernel.c */
    const uint64_t result = rotl(s[1] * 5, 7) * 9;
    const uint64_t t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3];
    s[2] ^= t; s[3] = rotl(s[3], 45);
    return result;
}

static inline uint64_t below(uint64_t *s, uint64_t n) {
    const uint64_t limit = (UINT64_MAX / n) * n;
    uint64_t x;
    do { x = next(s); } while (x >= limit);
    return x % n;
}

static inline double uniform(uint64_t *s) { return (double)(next(s) >> 11) * (1.0 / 9007199254740992.0); }

static inline int sign_of(int d) { return (d & 1) ? -1 : 1; }
static inline int family_of(int d) { return (d & 1) ? (((d + 5) % 10) / 2) : d / 2; }

typedef struct {
    int n;
    int32_t *nb, *sect, *idx, *coord;
    const int32_t *frozen;
} Tiling;

/* 1 if the edge leaving u in direction d has a tile on both sides and its two single arrows
 * disagree. */
static inline int edge_bad(const Tiling *t, int u, int d) {
    const int32_t *row = t->nb + 10 * u;
    int a = t->idx[u], b = t->idx[row[d]];
    if (!((a == 2 && b == 3) || (a == 3 && b == 2))) return 0;
    int k1 = 1, k2 = 1;
    while (k1 < 10 && row[(d + k1) % 10] < 0) k1++;
    while (k2 < 10 && row[(d + 10 - k2) % 10] < 0) k2++;
    int s = t->sect[u];
    if (!((s >> d) & 1) || !((s >> ((d + 10 - k2) % 10)) & 1)) return 0;
    return (k1 >= 3) != (k2 >= 3);
}

long long qc7_total_energy(int n, const int32_t *nb, const int32_t *sect, const int32_t *idx) {
    Tiling t = {n, (int32_t *)nb, (int32_t *)sect, (int32_t *)idx, 0, 0};
    long long e = 0;
    for (int u = 0; u < n; u++)
        for (int d = 0; d < 10; d += 2)
            if (nb[10 * u + d] >= 0) e += edge_bad(&t, u, d);
    return e;
}

/* Mismatched edges as (vertex, direction) with an even direction.  Returns their number. */
int qc7_bad_edges(int n, const int32_t *nb, const int32_t *sect, const int32_t *idx, int32_t *out, int room) {
    Tiling t = {n, (int32_t *)nb, (int32_t *)sect, (int32_t *)idx, 0, 0};
    int count = 0;
    for (int u = 0; u < n; u++)
        for (int d = 0; d < 10; d += 2)
            if (nb[10 * u + d] >= 0 && edge_bad(&t, u, d)) {
                if (count < room) { out[2 * count] = u; out[2 * count + 1] = d; }
                count++;
            }
    return count;
}

typedef struct { int dir[3], back[3], a[3], b[3]; } Hexagon;

/* 0: a hexagon whose flip is allowed.  2: not three edges.  3: the index rule forbids it.
 * 4: three edges but not three tiles (rim or pore wall).  5: a corner of a pinned tile. */
static inline int hexagon_at(const Tiling *t, int c, Hexagon *h) {
    const int32_t *row = t->nb + 10 * c;
    int deg = 0, mask = 0;
    for (int d = 0; d < 10; d++)
        if (row[d] >= 0) { if (deg < 3) h->dir[deg] = d; deg++; mask |= 1 << d; }
    if (deg != 3) return 2;
    if (t->sect[c] != mask) return 4;
    if (t->frozen[c]) return 5;
    int target = t->idx[c] + sign_of(h->dir[0]) + sign_of(h->dir[1]) + sign_of(h->dir[2]);
    if (target < 1 || target > 4) return 3;
    for (int m = 0; m < 3; m++) { h->a[m] = row[h->dir[m]]; h->back[m] = OPP(h->dir[m]); }
    h->b[0] = t->nb[10 * h->a[1] + h->dir[2]];
    h->b[1] = t->nb[10 * h->a[2] + h->dir[0]];
    h->b[2] = t->nb[10 * h->a[0] + h->dir[1]];
    return 0;
}

static inline int local_energy(const Tiling *t, int c, const int *dir, const int *a) {
    int e = 0;
    for (int m = 0; m < 3; m++) {
        e += edge_bad(t, c, dir[m]);
        for (int k = 0; k < 3; k++)
            if (k != m) e += edge_bad(t, a[m], dir[k]);
    }
    return e;
}

/* The flip at c: its three edges go, three new ones join it to the other three corners.
 * At a corner that loses an edge two tile corners merge; at one that gains an edge a tile
 * corner is cut in two.  Called with (back, b, a) it undoes itself exactly. */
static inline void do_flip(Tiling *t, int c, const int *dir, const int *a, const int *b) {
    for (int m = 0; m < 3; m++) {
        t->nb[10 * c + dir[m]] = -1;
        t->nb[10 * a[m] + OPP(dir[m])] = -1;
        t->sect[a[m]] &= ~(1 << OPP(dir[m]));
    }
    t->sect[c] = 0;
    for (int m = 0; m < 3; m++) {
        t->nb[10 * c + OPP(dir[m])] = b[m];
        t->nb[10 * b[m] + dir[m]] = c;
        t->sect[b[m]] |= 1 << dir[m];
        t->sect[c] |= 1 << OPP(dir[m]);
        int s = sign_of(dir[m]);
        t->idx[c] += s;
        t->coord[5 * c + family_of(dir[m])] += s;
    }
}

static inline int flip_and_cost(Tiling *t, int c, const Hexagon *h) {
    int before = local_energy(t, c, h->dir, h->a);
    do_flip(t, c, h->dir, h->a, h->b);
    return local_energy(t, c, h->back, h->b) - before;
}

static inline void undo_flip(Tiling *t, int c, const Hexagon *h) { do_flip(t, c, h->back, h->b, h->a); }

static inline int clamp(int d) { return d < -DMAX ? -DMAX : (d > DMAX ? DMAX : d); }

/* Energy change of the flip at c, or 1000 + status.  Carried out only if apply is not zero. */
int qc7_flip(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord, const int32_t *frozen,
             int c, int apply) {
    Tiling t = {n, nb, sect, idx, coord, frozen};
    Hexagon h;
    int status = hexagon_at(&t, c, &h);
    if (status) return 1000 + status;
    int delta = flip_and_cost(&t, c, &h);
    if (!apply) undo_flip(&t, c, &h);
    return delta;
}

/* Tiles as (vertex of the base corner, family i, family j), i < j.  Returns their number. */
int qc7_tiles(int n, const int32_t *nb, const int32_t *sect, int32_t *out) {
    int count = 0;
    for (int u = 0; u < n; u++) {
        const int32_t *row = nb + 10 * u;
        for (int d = 0; d < 10; d += 2) {
            if (row[d] < 0 || !((sect[u] >> d) & 1)) continue;
            int k = 1;
            while (k < 10 && row[(d + k) % 10] < 0) k++;
            int e = (d + k) % 10;
            if (k > 4 || (e & 1)) continue;
            int i = d / 2, j = e / 2;
            out[3 * count] = u;
            out[3 * count + 1] = i < j ? i : j;
            out[3 * count + 2] = i < j ? j : i;
            count++;
        }
    }
    return count;
}

/* ---- plain run: the loop of qc_run_general with the open-edge tiling.
 * counts: 0 accepted, 1 thermal refusal, 2 not three edges, 3 index rule, 4 open, 5 pinned,
 *         6..30 accepted moves by energy change -12..+12. */
long long qc7_run_plain(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord,
                        const int32_t *frozen, const int32_t *zone, const double *table,
                        long long attempts, uint64_t *pick, uint64_t *acc, long long *counts,
                        long long *energy, long long target) {
    Tiling t = {n, nb, sect, idx, coord, frozen};
    const uint64_t un = (uint64_t)n;
    const uint64_t limit = (UINT64_MAX / un) * un;
    Hexagon h;
    long long e = *energy, k = 0;
    while (k < attempts && e > target) {
        k++;
        uint64_t x;
        do { x = next(pick); } while (x >= limit);
        int c = (int)(x % un);
        int status = hexagon_at(&t, c, &h);
        if (status) { counts[status]++; continue; }
        int delta = flip_and_cost(&t, c, &h);
        int d = clamp(delta);
        double p = table[NDELTA * zone[c] + DMAX + d];
        int go = 1;
        if (delta > 0 || p < 1.0) go = uniform(acc) < p;
        if (go) { e += delta; counts[0]++; counts[6 + DMAX + d]++; }
        else { undo_flip(&t, c, &h); counts[1]++; }
    }
    *energy = e;
    return k;
}

/* ---- classes for the rejection-free run.
 * cls[v]: class of v (zone * 25 + 12 + energy change) or -1; pos[v]: its place in the list
 * of its class; members[class * n + place]; count[class]. */
typedef struct { int32_t *cls, *pos, *members, *count; const int32_t *zone; } Classes;

static inline void set_class(const Tiling *t, Classes *k, int v, int now) {
    int old = k->cls[v];
    if (old == now) return;
    if (old >= 0) {
        int32_t *list = k->members + (long long)old * t->n;
        int last = list[--k->count[old]];
        list[k->pos[v]] = last;
        k->pos[last] = k->pos[v];
    }
    if (now >= 0) {
        int32_t *list = k->members + (long long)now * t->n;
        k->pos[v] = k->count[now];
        list[k->count[now]++] = v;
    }
    k->cls[v] = now;
}

static inline int class_of(Tiling *t, const Classes *k, int v) {
    Hexagon h;
    if (hexagon_at(t, v, &h)) return -1;
    int delta = flip_and_cost(t, v, &h);
    undo_flip(t, v, &h);
    return NDELTA * k->zone[v] + DMAX + clamp(delta);
}

static inline void refresh(Tiling *t, Classes *k, int v) {
    set_class(t, k, v, class_of(t, k, v));
    const int32_t *row = t->nb + 10 * v;
    for (int d = 0; d < 10; d++)
        if (row[d] >= 0) set_class(t, k, row[d], class_of(t, k, row[d]));
}

void qc7_build(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord, const int32_t *frozen,
               const int32_t *zone, int zones, int32_t *cls, int32_t *pos, int32_t *members, int32_t *count) {
    Tiling t = {n, nb, sect, idx, coord, frozen};
    Classes k = {cls, pos, members, count, zone};
    for (int c = 0; c < zones * NDELTA; c++) count[c] = 0;
    for (int v = 0; v < n; v++) cls[v] = -1;
    for (int v = 0; v < n; v++) set_class(&t, &k, v, class_of(&t, &k, v));
}

/* Number of vertices whose stored class differs from a fresh one, plus list errors. */
int qc7_check(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord, const int32_t *frozen,
              const int32_t *zone, int zones, const int32_t *cls, const int32_t *pos,
              const int32_t *members, const int32_t *count) {
    Tiling t = {n, nb, sect, idx, coord, frozen};
    Classes k = {(int32_t *)cls, (int32_t *)pos, (int32_t *)members, (int32_t *)count, zone};
    int wrong = 0, listed = 0, in_class = 0;
    for (int v = 0; v < n; v++) {
        int c = class_of(&t, &k, v);
        if (c != cls[v]) wrong++;
        if (cls[v] >= 0) {
            in_class++;
            if (pos[v] >= count[cls[v]] || members[(long long)cls[v] * n + pos[v]] != v) wrong++;
        }
    }
    for (int c = 0; c < zones * NDELTA; c++) listed += count[c];
    if (listed != in_class) wrong++;
    return wrong;
}

/* ---- rejection-free run.
 * Runs from attempt number *time until the energy is `target` or below (returns 1), or the
 * next move would fall after attempt `t_end` (the clock is set to t_end; returns 0), or no
 * move is possible at this temperature (the clock is set to t_end; returns 2).
 * Streams: clock (one number per wait drawn), choice (one for the class, one or more for
 * the member).  A wait that reaches beyond t_end is dropped; the geometric law has no
 * memory, so a fresh wait drawn at t_end is exact.
 * counts as in qc7_run_plain, of which only 0 and 6..30 are used; counts[31] counts moves. */
int qc7_run(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord, const int32_t *frozen,
            const int32_t *zone, int zones, const double *table,
            int32_t *cls, int32_t *pos, int32_t *members, int32_t *count,
            long long *time, long long t_end, uint64_t *clock, uint64_t *choice,
            long long *counts, long long *energy, long long target) {
    Tiling t = {n, nb, sect, idx, coord, frozen};
    Classes k = {cls, pos, members, count, zone};
    const int nc = zones * NDELTA;
    long long now = *time, e = *energy;
    int result = 0;
    Hexagon h;
    for (;;) {
        if (e <= target) { result = 1; break; }
        if (now >= t_end) { now = t_end; break; }
        double w = 0.0;
        for (int c = 0; c < nc; c++)
            if (count[c]) w += count[c] * table[c];
        if (w <= 0.0) { now = t_end; result = 2; break; }
        double q = w / n;
        double wait = 1.0;
        if (q < 1.0) {
            double u = 1.0 - uniform(clock);                     /* in (0, 1] */
            wait = 1.0 + floor(log(u) / log1p(-q));
        }
        if (wait > (double)(t_end - now)) { now = t_end; break; }
        now += (long long)wait;
        double r = uniform(choice) * w;
        int chosen = -1;
        for (int c = 0; c < nc; c++) {
            if (!count[c] || table[c] <= 0.0) continue;
            chosen = c;
            double part = count[c] * table[c];
            if (r < part) break;
            r -= part;
        }
        int v = members[(long long)chosen * n + (long long)below(choice, (uint64_t)count[chosen])];
        hexagon_at(&t, v, &h);
        int delta = flip_and_cost(&t, v, &h);
        e += delta;
        counts[0]++;
        counts[6 + DMAX + clamp(delta)]++;
        refresh(&t, &k, v);
        for (int m = 0; m < 3; m++) { refresh(&t, &k, h.a[m]); refresh(&t, &k, h.b[m]); }
    }
    *time = now;
    *energy = e;
    return result;
}

void qc7_seed(uint64_t seed, uint64_t *s) {
    for (int k = 0; k < 4; k++) {
        uint64_t z = (seed += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        s[k] = z ^ (z >> 31);
    }
}
