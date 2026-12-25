/* M9: the four-level model with pores and pinned tiles under a temperature that depends on place
 * and time, where "place" is the distance a cold front has to travel to get there.
 *
 * The state, the moves, open edges, pinned tiles and streams are those of kernel_open.c (M7),
 * which is included and not changed. The temperature is that of kernel_front.c (M8) with one
 * change: the distance y from the seed line is replaced by the *arrival length* A(place), read
 * from a table over the periodic cell. With A = y a front is M8's straight front; with A = the
 * shortest way round a pore the front bends round it and its two arms meet behind it.
 *
 * Temperature of a flip: read at the centre of its hexagon, which the flip does not move, so a
 * flip and its reverse read the same temperature (M8). Between the points of the table A is
 * interpolated linearly in each direction, so it is a function of the place alone.
 *
 * Profiles (kind), time in sweeps of n attempts from the start of the profile:
 *   0 flat     beta = cold everywhere (may be infinite)
 *   1 uniform  beta = hot + (cold - hot) min(1, time / ramp) everywhere
 *   2 front    cold where A <= Y = start + speed * time, hot from A = Y + ramp on, linear between
 * freeze (kind 2 only): a flip at a place with Y - A >= freeze is refused; infinite = never.
 *
 * Doors. A flip changes two edges of one ribbon, the two parallel edges of its hexagon. Its energy
 * change is odd exactly when one of them is open: then one mismatch has left through the wall, or
 * come in, alone. Such a flip is booked to the open edge. doors[10 v + d], with v the lower vertex
 * of the edge and d = 2 family, counts the mismatches that came in there, doors[10 v + d + 1] those
 * that left. The open edges never move, so their names stay. doors[10 n] counts odd flips that do
 * not fit this description; it must stay 0.
 */
#include "kernel_open.c"

typedef struct {
    double frac[10];                       /* label (five numbers) -> fractions of the two periods */
    double start, speed, ramp, hot, cold, freeze;
    int g1, g2;
    const double *arrival;                 /* g1 x g2 values, point (i, j) at fractions i/g1, j/g2 */
} Arrival;

static inline double arrival_at(const Arrival *p, double f1, double f2) {
    f1 = (f1 - floor(f1)) * p->g1;
    f2 = (f2 - floor(f2)) * p->g2;
    int i = (int)f1, j = (int)f2;
    double a = f1 - i, b = f2 - j;
    if (i >= p->g1) i -= p->g1;            /* a fraction rounded up to 1 */
    if (j >= p->g2) j -= p->g2;
    int i1 = i + 1 == p->g1 ? 0 : i + 1, j1 = j + 1 == p->g2 ? 0 : j + 1;
    const double *t = p->arrival;
    return (1 - a) * ((1 - b) * t[(long long)i * p->g2 + j] + b * t[(long long)i * p->g2 + j1])
               + a * ((1 - b) * t[(long long)i1 * p->g2 + j] + b * t[(long long)i1 * p->g2 + j1]);
}

static Arrival unpack(const double *q, const double *table, int g1, int g2) {
    Arrival p;
    for (int k = 0; k < 10; k++) p.frac[k] = q[k];
    p.start = q[10]; p.speed = q[11]; p.ramp = q[12]; p.hot = q[13]; p.cold = q[14]; p.freeze = q[15];
    p.g1 = g1; p.g2 = g2; p.arrival = table;
    return p;
}

/* Arrival length of the centre of the hexagon h at c, before its flip. */
static inline double hexagon_arrival(const Arrival *p, const int32_t *coord, int c, const Hexagon *h) {
    double f[2] = {0, 0};
    for (int k = 0; k < 2; k++) {
        for (int a = 0; a < 5; a++) f[k] += p->frac[5 * k + a] * coord[5 * c + a];
        for (int m = 0; m < 3; m++) f[k] += 0.5 * sign_of(h->dir[m]) * p->frac[5 * k + family_of(h->dir[m])];
    }
    return arrival_at(p, f[0], f[1]);
}

/* Inverse temperature there and then; -1 where the front has stopped the flips. */
static inline double beta_of(int kind, const Arrival *p, double arrival, double time) {
    double x;
    if (kind == 0) return p->cold;
    if (kind == 1) {
        x = p->ramp > 0 ? time / p->ramp : 1.0;
    } else {
        double behind = p->start + p->speed * time - arrival;
        if (behind >= p->freeze) return -1.0;
        x = p->ramp > 0 ? 1.0 + behind / p->ramp : (behind >= 0 ? 1.0 : 0.0);
    }
    if (x >= 1.0) return p->cold;
    if (x <= 0.0) return p->hot;
    return p->hot + (p->cold - p->hot) * x;
}

/* For tests: arrival length (out[0]) and inverse temperature (out[1]) a flip at c would read
 * now. Returns the status of the flip (0: allowed). */
int qc9_beta(int n, const int32_t *nb, const int32_t *sect, const int32_t *idx, const int32_t *coord,
             const int32_t *frozen, int c, int kind, const double *profile, const double *table,
             int g1, int g2, double time, double *out) {
    Tiling t = {n, (int32_t *)nb, (int32_t *)sect, (int32_t *)idx, (int32_t *)coord, frozen};
    Arrival p = unpack(profile, table, g1, g2);
    Hexagon h;
    int status = hexagon_at(&t, c, &h);
    if (status) return status;
    out[0] = hexagon_arrival(&p, coord, c, &h);
    out[1] = beta_of(kind, &p, out[0], time);
    return 0;
}

/* Arrival length at m places given by their two fractions. */
void qc9_arrival(int m, const double *fractions, const double *table, int g1, int g2, double *out) {
    Arrival p;
    p.g1 = g1; p.g2 = g2; p.arrival = table;
    for (int k = 0; k < m; k++) out[k] = arrival_at(&p, fractions[2 * k], fractions[2 * k + 1]);
}

static inline int is_open(const Tiling *t, int u, int d) {     /* no tile on one side of the edge */
    const int32_t *row = t->nb + 10 * u;
    int k = 1;
    while (k < 10 && row[(d + 10 - k) % 10] < 0) k++;
    return !((t->sect[u] >> d) & 1) || !((t->sect[u] >> ((d + 10 - k) % 10)) & 1);
}

/* Books the flip just made at c (h as it was before it), whose energy change is odd. */
static void book_door(Tiling *t, int c, const Hexagon *h, int delta, long long *doors) {
    int from[6], dir[6], now[6], hit = -1, hits = 0, m = 0;
    for (int k = 0; k < 3; k++)                /* outer edges 2k and 2k + 1 are the parallel pair k */
        for (int j = 0; j < 3; j++)
            if (j != k) { from[m] = h->a[j]; dir[m] = h->dir[k]; m++; }
    for (m = 0; m < 6; m++) now[m] = edge_bad(t, from[m], dir[m]);
    undo_flip(t, c, h);
    for (m = 0; m < 6; m++)
        if (edge_bad(t, from[m], dir[m]) != now[m]) { hit = m; hits++; }
    do_flip(t, c, h->dir, h->a, h->b);
    if (hits != 1 || delta < -1 || delta > 1 || !is_open(t, from[hit ^ 1], dir[hit])) {
        doors[10LL * t->n]++;
        return;
    }
    int u = from[hit ^ 1], d = dir[hit];
    if (d & 1) { u = t->nb[10 * u + d]; d = OPP(d); }
    doors[10LL * u + d + (delta < 0)]++;
}

/* One attempt after another: uniform pick of a vertex, Metropolis or heat bath.
 * counts: 0 accepted, 1 thermal refusal, 2 not three edges, 3 index rule, 4 open, 5 pinned,
 *         6..30 accepted by energy change -12..12, 31 stopped behind the front.
 * `before`: attempts since the start of the profile. Use of the streams as in kernel_front.c, so
 * that on a cell without a pore the two kernels make the same moves. Returns the energy. */
long long qc9_run(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord, const int32_t *frozen,
                  int kind, const double *profile, const double *table, int g1, int g2, int heat_bath,
                  long long before, long long attempts, uint64_t *pick, uint64_t *acc, long long *counts,
                  long long *doors, long long energy) {
    Tiling t = {n, nb, sect, idx, coord, frozen};
    const Arrival p = unpack(profile, table, g1, g2);
    const int stops = kind == 2 && p.freeze < HUGE_VAL;
    const uint64_t un = (uint64_t)n;
    const uint64_t limit = (UINT64_MAX / un) * un;
    Hexagon h;
    for (long long k = 0; k < attempts; k++) {
        uint64_t x;
        do { x = next(pick); } while (x >= limit);
        int c = (int)(x % un);
        int status = hexagon_at(&t, c, &h);
        if (status) { counts[status]++; continue; }
        const double now = (double)(before + k) / n;
        double arrival = 0;
        if (stops) {
            arrival = hexagon_arrival(&p, coord, c, &h);
            if (beta_of(kind, &p, arrival, now) < 0) { counts[31]++; continue; }
        } else if (kind == 2) {
            arrival = hexagon_arrival(&p, coord, c, &h);
        }
        int delta = flip_and_cost(&t, c, &h);
        double prob = 1.0;
        if (delta == 0) {
            if (heat_bath) prob = 0.5;
        } else if (delta > 0 || heat_bath) {
            double b = beta_of(kind, &p, arrival, now);
            prob = heat_bath ? 1.0 / (1.0 + exp(b * delta)) : exp(-b * delta);
        }
        int go = 1;
        if (delta > 0 || prob < 1.0) go = uniform(acc) < prob;
        if (go) {
            energy += delta;
            counts[0]++;
            counts[6 + DMAX + clamp(delta)]++;
            if (delta & 1) book_door(&t, c, &h, delta, doors);
        } else {
            undo_flip(&t, c, &h);
            counts[1]++;
        }
    }
    return energy;
}

/* The rejection-free run of kernel_open.c (qc7_run, see there), which also books the doors: same
 * streams, same path (tested move for move). */
int qc9_advance(int n, int32_t *nb, int32_t *sect, int32_t *idx, int32_t *coord, const int32_t *frozen,
                const int32_t *zone, int zones, const double *table,
                int32_t *cls, int32_t *pos, int32_t *members, int32_t *count,
                long long *time, long long t_end, uint64_t *clock, uint64_t *choice,
                long long *counts, long long *doors, long long *energy, long long target) {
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
            double u = 1.0 - uniform(clock);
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
        if (delta & 1) book_door(&t, v, &h, delta, doors);
        refresh(&t, &k, v);
        for (int m = 0; m < 3; m++) { refresh(&t, &k, h.a[m]); refresh(&t, &k, h.b[m]); }
    }
    *time = now;
    *energy = e;
    return result;
}
