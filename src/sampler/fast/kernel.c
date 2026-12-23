/* M5: compiled copy of the uniform-pick Metropolis sampler for the four-level model on a
 * periodic cell (Tang and Jaric, PRB 41, 4524 (1990), Sec. III A and VI A, Eq. 6.1).
 *
 * It is a second, independent implementation of the model, not a translation of the M1-M4
 * code: the tiling is stored as a graph of vertices, and the energy is counted from angles.
 *
 * State.  Every vertex has ten slots, one per direction d = 0..9 at the angle 36 d degrees.
 * +e_a is d = 2a, -e_a is d = (2a + 5) mod 10.  nb[10 v + d] is the vertex reached from v by
 * the edge in direction d, or -1 if there is no such edge.  idx[v] is the vertex index
 * (1..4), coord[5 v + a] an integer label of the vertex (any periodic image).
 *
 * Tiles.  The cell has no holes, so two edges that are neighbours in the ring of edges round
 * a vertex bound one tile, whose angle there is 36 times the difference of their directions.
 *
 * Energy.  Number of (SS)- bonds.  Single arrows sit on the edges between index 2 and 3; such
 * an edge is mismatched exactly when the angles of its two tiles at one of its ends are one
 * acute and one obtuse (de Bruijn 1981, lemma before Theorem 5.1; M3 research note).
 *
 * Move.  A vertex with exactly three edges is the centre of a hexagon.  The flip takes the
 * centre c to c' = c + d1 + d2 + d3 and joins it to the three corners of the hexagon that were
 * not joined to c.  The new centre keeps the slot of the old one, so the vertex list has the
 * same length in every state and a uniform pick needs no correction.  A flip that would give
 * the centre an index outside 1..4 is refused.
 */
#include <stdint.h>

#define OPP(d) (((d) + 5) % 10)

static inline uint64_t rotl(const uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }

/* xoshiro256** (Blackman and Vigna 2018), public domain reference algorithm. */
static inline uint64_t next(uint64_t *s) {
    const uint64_t result = rotl(s[1] * 5, 7) * 9;
    const uint64_t t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3];
    s[2] ^= t; s[3] = rotl(s[3], 45);
    return result;
}

/* splitmix64, used only to fill the four words of a stream from one seed. */
void qc_seed(uint64_t seed, uint64_t *s) {
    for (int k = 0; k < 4; k++) {
        uint64_t z = (seed += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        s[k] = z ^ (z >> 31);
    }
}

/* Uniform integer in 0..n-1 without modulo bias (values above the last full multiple of n are
 * thrown away). */
static inline uint64_t below(uint64_t *s, uint64_t n, uint64_t limit) {
    uint64_t x;
    do { x = next(s); } while (x >= limit);
    return x % n;
}

static inline int sign_of(int d) { return (d & 1) ? -1 : 1; }
static inline int family_of(int d) { return (d & 1) ? (((d + 5) % 10) / 2) : d / 2; }

/* 1 if the edge leaving u in direction d is a mismatched pair of single arrows. */
static inline int edge_bad(const int32_t *nb, const int32_t *idx, int u, int d) {
    const int32_t *row = nb + 10 * u;
    int w = row[d];
    int a = idx[u], b = idx[w];
    if (!((a == 2 && b == 3) || (a == 3 && b == 2))) return 0;
    int k1 = 1, k2 = 1;
    while (k1 < 10 && row[(d + k1) % 10] < 0) k1++;
    while (k2 < 10 && row[(d + 10 - k2) % 10] < 0) k2++;
    return (k1 >= 3) != (k2 >= 3);
}

long long qc_total_energy(int n, const int32_t *nb, const int32_t *idx) {
    long long e = 0;
    for (int u = 0; u < n; u++)
        for (int d = 0; d < 10; d += 2)            /* every edge has one end where it runs along +e_a */
            if (nb[10 * u + d] >= 0) e += edge_bad(nb, idx, u, d);
    return e;
}

/* The three directions of the edges at c; returns the number of edges. */
static inline int directions(const int32_t *nb, int c, int *dir) {
    const int32_t *row = nb + 10 * c;
    int deg = 0;
    for (int d = 0; d < 10; d++)
        if (row[d] >= 0) { if (deg < 3) dir[deg] = d; deg++; }
    return deg;
}

/* Mismatches on the twelve edges of the hexagon centred on c (three inner, six on the outline,
 * the other three edges of the small cube are not there). a[m] are the corners joined to c. */
static inline int local_energy(const int32_t *nb, const int32_t *idx, int c, const int *dir, const int *a) {
    int e = 0;
    for (int m = 0; m < 3; m++) {
        e += edge_bad(nb, idx, c, dir[m]);
        for (int k = 0; k < 3; k++)
            if (k != m) e += edge_bad(nb, idx, a[m], dir[k]);
    }
    return e;
}

/* Carry out the flip at c (degree three, directions dir).  Calling it again with the opposite
 * directions undoes it exactly. */
static inline void do_flip(int32_t *nb, int32_t *idx, int32_t *coord, int c, const int *dir,
                           const int *a, const int *b) {
    for (int m = 0; m < 3; m++) {
        nb[10 * c + dir[m]] = -1;
        nb[10 * a[m] + OPP(dir[m])] = -1;
    }
    for (int m = 0; m < 3; m++) {
        nb[10 * c + OPP(dir[m])] = b[m];
        nb[10 * b[m] + dir[m]] = c;
        int s = sign_of(dir[m]);
        idx[c] += s;
        coord[5 * c + family_of(dir[m])] += s;
    }
}

/* The hexagon at c, if there is one whose flip the index rule allows.
 * Returns 0 and fills dir, back, a, b; 2 if c has not exactly three edges; 3 if the new centre
 * would leave the four index levels. */
typedef struct { int dir[3], back[3], a[3], b[3]; } Hexagon;

static inline int hexagon_at(const int32_t *nb, const int32_t *idx, int c, Hexagon *h) {
    if (directions(nb, c, h->dir) != 3) return 2;
    int target = idx[c] + sign_of(h->dir[0]) + sign_of(h->dir[1]) + sign_of(h->dir[2]);
    if (target < 1 || target > 4) return 3;
    for (int m = 0; m < 3; m++) { h->a[m] = nb[10 * c + h->dir[m]]; h->back[m] = OPP(h->dir[m]); }
    h->b[0] = nb[10 * h->a[1] + h->dir[2]];   /* corner opposite a[0]: reached by the other two steps */
    h->b[1] = nb[10 * h->a[2] + h->dir[0]];
    h->b[2] = nb[10 * h->a[0] + h->dir[1]];
    return 0;
}

/* Flip the hexagon and return the energy change (counted before and after on its twelve edges). */
static inline int flip_and_cost(int32_t *nb, int32_t *idx, int32_t *coord, int c, const Hexagon *h) {
    int before = local_energy(nb, idx, c, h->dir, h->a);
    do_flip(nb, idx, coord, c, h->dir, h->a, h->b);
    return local_energy(nb, idx, c, h->back, h->b) - before;
}

static inline void undo_flip(int32_t *nb, int32_t *idx, int32_t *coord, int c, const Hexagon *h) {
    do_flip(nb, idx, coord, c, h->back, h->b, h->a);
}

/* One chosen vertex, for tests and for moves by hand.  Returns the energy change of the flip
 * at c, or 1002 (not a hexagon) or 1003 (forbidden by the index rule).  The flip is carried
 * out only if apply is not zero. */
int qc_flip(int32_t *nb, int32_t *idx, int32_t *coord, int c, int apply) {
    Hexagon h;
    int status = hexagon_at(nb, idx, c, &h);
    if (status) return 1000 + status;
    int delta = flip_and_cost(nb, idx, coord, c, &h);
    if (!apply) undo_flip(nb, idx, coord, c, &h);
    return delta;
}

/* counts: 0 accepted, 1 thermal refusal, 2 not a hexagon, 3 forbidden by the index rule,
 *         4..28 accepted moves by energy change -12..+12.
 * pacc[k] = acceptance probability of an energy change +k, k = 0..12 (pacc[0] = 1).
 * One number of the pick stream per attempt; one number of the accept stream only when the
 * move costs energy.  Returns the energy after the run. */
long long qc_run(int n, int32_t *nb, int32_t *idx, int32_t *coord, const double *pacc,
                 long long attempts, uint64_t *pick, uint64_t *acc, long long *counts,
                 long long energy) {
    const uint64_t un = (uint64_t)n;
    const uint64_t limit = (UINT64_MAX / un) * un;
    Hexagon h;
    for (long long t = 0; t < attempts; t++) {
        int c = (int)below(pick, un, limit);
        int status = hexagon_at(nb, idx, c, &h);
        if (status) { counts[status]++; continue; }
        int delta = flip_and_cost(nb, idx, coord, c, &h);
        int go = 1;
        if (delta > 0) {
            double u = (double)(next(acc) >> 11) * (1.0 / 9007199254740992.0);
            go = u < pacc[delta > 12 ? 12 : delta];
        }
        if (go) {
            energy += delta;
            counts[0]++;
            counts[4 + 12 + (delta < -12 ? -12 : (delta > 12 ? 12 : delta))]++;
        } else {
            undo_flip(nb, idx, coord, c, &h);
            counts[1]++;
        }
    }
    return energy;
}

/* Numbers of the two streams, for tests of the generator: n_pick integers below n into out_pick,
 * n_acc uniform numbers into out_acc. */
void qc_draw(int n, uint64_t *pick, uint64_t *acc, int n_pick, int32_t *out_pick, int n_acc, double *out_acc) {
    const uint64_t un = (uint64_t)n;
    const uint64_t limit = (UINT64_MAX / un) * un;
    for (int k = 0; k < n_pick; k++) out_pick[k] = (int32_t)below(pick, un, limit);
    for (int k = 0; k < n_acc; k++) out_acc[k] = (double)(next(acc) >> 11) * (1.0 / 9007199254740992.0);
}

/* Tiles as (vertex of the base corner, family i, family j), i < j.  Returns their number. */
int qc_tiles(int n, const int32_t *nb, int32_t *out) {
    int count = 0;
    for (int u = 0; u < n; u++) {
        const int32_t *row = nb + 10 * u;
        for (int d = 0; d < 10; d += 2) {
            if (row[d] < 0) continue;
            int k = 1;
            while (k < 10 && row[(d + k) % 10] < 0) k++;
            int e = (d + k) % 10;
            if (k > 4 || (e & 1)) continue;        /* the next edge must also run along +e */
            int i = d / 2, j = e / 2;
            out[3 * count] = u;
            out[3 * count + 1] = i < j ? i : j;
            out[3 * count + 2] = i < j ? j : i;
            count++;
        }
    }
    return count;
}

/* Number of vertices whose flip is allowed (three edges, new index inside 1..4). */
int qc_flippable(int n, const int32_t *nb, const int32_t *idx) {
    int count = 0, dir[3];
    for (int c = 0; c < n; c++) {
        if (directions(nb, c, dir) != 3) continue;
        int target = idx[c] + sign_of(dir[0]) + sign_of(dir[1]) + sign_of(dir[2]);
        if (target >= 1 && target <= 4) count++;
    }
    return count;
}

/* M6.  The general run: the moves of qc_run, attempt by attempt, with three additions.
 *
 * 1. Stop at a target.  The run ends after the attempt that brings the energy to `target` or
 *    below (at once if it is there already), or after `attempts` attempts.  It returns the
 *    number of attempts made, so a first-passage time is read at the flip where it happens.
 *    A target below any possible energy (the caller passes a large negative number) never
 *    stops the run.
 * 2. A full acceptance table.  table[25 z + 12 + d] is the probability of accepting a move
 *    of energy change d (-12..12) picked at a vertex of zone z.  Metropolis has 1 for d <= 0
 *    and exp(-beta d) for d > 0; heat bath (Glauber) has 1 / (1 + exp(beta d)).
 * 3. Zones.  zone[v] (0 .. zones-1) chooses the row of the table by the picked vertex, so
 *    parts of the cell can be held at different temperatures (damage of a region in M6,
 *    a moving front later).  A vertex keeps its slot, and with it its zone, when it flips.
 *
 * Streams: one number of the pick stream per attempt; one number of the accept stream when
 * the move costs energy (as qc_run does, also at beta = 0) or its acceptance probability is
 * below 1.  With one zone and the Metropolis table the moves and the use of both streams are
 * those of qc_run exactly (tested). */
long long qc_run_general(int n, int32_t *nb, int32_t *idx, int32_t *coord, const int32_t *zone,
                         const double *table, long long attempts, uint64_t *pick, uint64_t *acc,
                         long long *counts, long long *energy, long long target) {
    const uint64_t un = (uint64_t)n;
    const uint64_t limit = (UINT64_MAX / un) * un;
    Hexagon h;
    long long e = *energy, t = 0;
    while (t < attempts && e > target) {
        t++;
        int c = (int)below(pick, un, limit);
        int status = hexagon_at(nb, idx, c, &h);
        if (status) { counts[status]++; continue; }
        int delta = flip_and_cost(nb, idx, coord, c, &h);
        int d = delta < -12 ? -12 : (delta > 12 ? 12 : delta);
        double p = table[25 * zone[c] + 12 + d];
        int go = 1;
        if (delta > 0 || p < 1.0) {
            double u = (double)(next(acc) >> 11) * (1.0 / 9007199254740992.0);
            go = u < p;
        }
        if (go) {
            e += delta;
            counts[0]++;
            counts[4 + 12 + d]++;
        } else {
            undo_flip(nb, idx, coord, c, &h);
            counts[1]++;
        }
    }
    *energy = e;
    return t;
}
