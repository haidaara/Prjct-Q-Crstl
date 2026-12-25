/* M9: mismatches as walkers on one ribbon piece, independent of all other ribbons.
 *
 * Sites 0..m-1 are the single-arrow rungs of the piece between two tiles, each empty or with one
 * mismatch of side +1 or -1. Every walker tries a step to each neighbour site at rate 1. Onto an
 * empty site: it moves. Onto the opposite side: both vanish (a pair). Onto the same side: refused.
 * A step off an end is refused, unless the end is a door whose present sign lets this side out:
 * then the walker leaves and the door turns. Nothing is created: the model of a quench to T = 0.
 *
 * side     m values, changed in place
 * door     door[0], door[1]: the side the start and the end door would let out now, 0 for no door
 * times    readings; out[2 r], out[2 r + 1]: walkers gone through doors and in pairs until times[r]
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

static uint64_t s[4];
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t next(void) {
    uint64_t r = rotl(s[1] * 5, 7) * 9, t = s[1] << 17;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 45);
    return r;
}
static inline double uniform(void) { return (double)(next() >> 11) * (1.0 / 9007199254740992.0); }

void walk_seed(uint64_t seed) {
    for (int k = 0; k < 4; k++) {
        uint64_t z = (seed += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        s[k] = z ^ (z >> 31);
    }
}

void walk_piece(int m, const int32_t *start, const int32_t *door0, int readings, const double *times,
                int copies, double *out) {
    int32_t *side = malloc(sizeof(int32_t) * (m + 1)), *at = malloc(sizeof(int32_t) * (m + 1));
    for (int k = 0; k < copies; k++) {
        int n = 0, door[2] = {door0[0], door0[1]}, r = 0;
        long long gone = 0, paired = 0;
        for (int i = 0; i < m; i++) { side[i] = start[i]; if (start[i]) at[n++] = i; }
        int plus = 0;
        for (int i = 0; i < m; i++) plus += start[i] > 0;
        double t = 0;
        while (r < readings) {
            /* over when one side is left and no door lets it out */
            const int minus = n - plus;
            const int over = !(plus && minus) && !(plus && (door[0] > 0 || door[1] > 0))
                             && !(minus && (door[0] < 0 || door[1] < 0));
            t += !over ? -log(1.0 - uniform()) / (2.0 * n) : INFINITY;
            while (r < readings && (over || times[r] < t)) { out[2 * r] += gone; out[2 * r + 1] += paired; r++; }
            if (r == readings) break;
            int w = (int)(uniform() * n), i = at[w], j = i + ((next() >> 63) ? 1 : -1);
            if (j < 0 || j >= m) {
                int e = j < 0 ? 0 : 1;
                if (door[e] != side[i]) continue;
                door[e] = -door[e]; plus -= side[i] > 0; side[i] = 0; at[w] = at[--n]; gone++;
            } else if (!side[j]) {
                side[j] = side[i]; side[i] = 0; at[w] = j;
            } else if (side[j] != side[i]) {
                side[i] = side[j] = 0;
                at[w] = at[--n];
                for (int q = 0; q < n; q++) if (at[q] == j) { at[q] = at[--n]; break; }
                plus--;
                paired += 2;
            }
        }
    }
    for (int r = 0; r < 2 * readings; r++) out[r] /= copies;
    free(side); free(at);
}
