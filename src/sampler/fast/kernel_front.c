/* M8: the four-level model on a periodic cell with a temperature that depends on place and
 * time, and a pinned strip.
 *
 * The state, the moves, the energy and the streams are those of kernel.c (M5), which is
 * included and not changed: uniform pick of a vertex, three edges or no move, index 1..4.
 * New are the temperature of a move, read at the moment and place of the move, and frozen
 * vertices, whose flips are refused.
 *
 * Temperature of a flip.  A flip and its reverse must read the same temperature, or the pair
 * of moves would push the tiling in one direction even in a temperature that does not change
 * in time.  The flip moves the centre vertex but not the hexagon, so the place is the centre
 * of the hexagon: the vertex plus half the sum of its three edges, before the flip as after.
 *
 * Place.  s is the coordinate of a point across the front (axis . label).  y is the distance
 * from the seed line s = 0 round the cell of height H, 0 <= y <= H/2.
 *
 * Profiles (kind).  cold and hot are inverse temperatures; time is counted in sweeps of n
 * attempts from the start of the profile.
 *   0 flat     beta = cold everywhere, always (may be infinite)
 *   1 uniform  beta = hot + (cold - hot) min(1, time / ramp) everywhere
 *   2 front    cold up to y = Y = start + speed * time, hot from Y + ramp on, linear between:
 *              two mirror fronts that run outward from the seed line
 * In kind 1 ramp is a time, in kind 2 a length.  A ramp of 0 is a step.
 */
#include <math.h>
#include "kernel.c"

typedef struct {
    double axis[5];
    double height, start, speed, ramp, hot, cold;
} Profile;

static inline double beta_at(int kind, const Profile *p, double s, double time) {
    double x;
    if (kind == 0) return p->cold;
    if (kind == 1) {
        x = p->ramp > 0 ? time / p->ramp : 1.0;
    } else {
        double y = fabs(s - p->height * floor(s / p->height + 0.5));
        double behind = p->start + p->speed * time - y;      /* > 0: inside the cold part */
        x = p->ramp > 0 ? 1.0 + behind / p->ramp : (behind >= 0 ? 1.0 : 0.0);
    }
    if (x >= 1.0) return p->cold;
    if (x <= 0.0) return p->hot;
    return p->hot + (p->cold - p->hot) * x;
}

static Profile unpack(const double *q) {
    Profile p;
    for (int a = 0; a < 5; a++) p.axis[a] = q[a];
    p.height = q[5]; p.start = q[6]; p.speed = q[7]; p.ramp = q[8]; p.hot = q[9]; p.cold = q[10];
    return p;
}

/* Coordinate s of the centre of the hexagon h at c.  after = 1 if the flip has been done
 * (the directions of h are those before the flip). */
static inline double centre_of(const Profile *p, const int32_t *coord, int c, const Hexagon *h, int after) {
    double s = 0, half = after ? -0.5 : 0.5;
    for (int a = 0; a < 5; a++) s += p->axis[a] * coord[5 * c + a];
    for (int m = 0; m < 3; m++) s += half * sign_of(h->dir[m]) * p->axis[family_of(h->dir[m])];
    return s;
}

/* Inverse temperature a flip at c would read now; -1 if c is not the centre of a hexagon
 * whose flip the index rule allows.  For tests. */
double qc8_beta(const int32_t *nb, const int32_t *idx, const int32_t *coord, int c, int kind,
                const double *profile, double time) {
    Profile p = unpack(profile);
    Hexagon h;
    if (hexagon_at(nb, idx, c, &h)) return -1.0;
    return beta_at(kind, &p, centre_of(&p, coord, c, &h, 0), time);
}

/* counts as in kernel.c (0 accepted, 1 thermal refusal, 2 not a hexagon, 3 forbidden, 4..28
 * accepted by energy change -12..12), and 29: a frozen vertex was picked.
 * heat_bath = 0: Metropolis, min(1, exp(-beta d)); 1: 1 / (1 + exp(beta d)).
 * `before` is the number of attempts since the start of the profile.
 * Use of the streams as in qc_run_general: a number of the accept stream when the move costs
 * energy or its probability is below 1. */
long long qc8_run(int n, int32_t *nb, int32_t *idx, int32_t *coord, const int32_t *frozen, int kind,
                  const double *profile, int heat_bath, long long before, long long attempts,
                  uint64_t *pick, uint64_t *acc, long long *counts, long long energy) {
    const uint64_t un = (uint64_t)n;
    const uint64_t limit = (UINT64_MAX / un) * un;
    const Profile p = unpack(profile);
    Hexagon h;
    for (long long t = 0; t < attempts; t++) {
        int c = (int)below(pick, un, limit);
        if (frozen[c]) { counts[29]++; continue; }
        int status = hexagon_at(nb, idx, c, &h);
        if (status) { counts[status]++; continue; }
        int delta = flip_and_cost(nb, idx, coord, c, &h);
        double prob = 1.0;
        if (delta > 0 || heat_bath) {
            if (delta == 0) {
                prob = heat_bath ? 0.5 : 1.0;
            } else {
                double b = beta_at(kind, &p, centre_of(&p, coord, c, &h, 1), (double)(before + t) / n);
                prob = heat_bath ? 1.0 / (1.0 + exp(b * delta)) : exp(-b * delta);
            }
        }
        int go = 1;
        if (delta > 0 || prob < 1.0) {
            double u = (double)(next(acc) >> 11) * (1.0 / 9007199254740992.0);
            go = u < prob;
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

/* Mismatched edges as (vertex, family), the edge running along +e_family from the vertex.
 * Returns their number; at most `room` are written. */
int qc8_bad_edges(int n, const int32_t *nb, const int32_t *idx, int32_t *out, int room) {
    int k = 0;
    for (int u = 0; u < n; u++)
        for (int d = 0; d < 10; d += 2)
            if (nb[10 * u + d] >= 0 && edge_bad(nb, idx, u, d)) {
                if (k < room) { out[2 * k] = u; out[2 * k + 1] = d / 2; }
                k++;
            }
    return k;
}
