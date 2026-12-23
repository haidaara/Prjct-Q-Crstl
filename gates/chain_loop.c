/* The reading loop of gates/stage3_chains.chain in C: a sweep of the kernel, then energy, flippable places and mean
   index, once per reading. The kernels of src/sampler/fast do every move; their functions are passed in as pointers. */
typedef long long ll;
typedef unsigned long long u64;

typedef ll (*plain_run)(int, int *, int *, int *, double *, ll, u64 *, u64 *, ll *, ll);
typedef int (*plain_flips)(int, int *, int *);
typedef ll (*open_run)(int, int *, int *, int *, int *, int *, int *, double *, ll, u64 *, u64 *, ll *, ll *, ll);
typedef void (*open_build)(int, int *, int *, int *, int *, int *, int *, int, int *, int *, int *, int *);

static double mean_of(const int *idx, int n)
{
    ll sum = 0;
    for (int i = 0; i < n; i++) sum += idx[i];
    return (double)sum / n;
}

ll loop_plain(plain_run run, plain_flips flips, int n, int *nb, int *idx, int *coord, double *pacc, u64 *pick, u64 *accept,
              ll *counts, ll energy, ll every, ll samples, double *e, double *f, double *m)
{
    for (ll k = 0; k < samples; k++) {
        energy = run(n, nb, idx, coord, pacc, every * n, pick, accept, counts, energy);
        e[k] = (double)energy;
        f[k] = flips(n, nb, idx);
        m[k] = mean_of(idx, n);
    }
    return energy;
}

ll loop_open(open_run run, open_build build, int n, int *nb, int *sect, int *idx, int *coord, int *frozen, int *zone, int zones,
             double *table, int *cls, int *pos, int *members, int *count, int classes, u64 *pick, u64 *accept, ll *counts,
             ll energy, ll every, ll samples, double *e, double *f, double *m)
{
    for (ll k = 0; k < samples; k++) {
        run(n, nb, sect, idx, coord, frozen, zone, table, every * n, pick, accept, counts, &energy, -(1LL << 62));
        build(n, nb, sect, idx, coord, frozen, zone, zones, cls, pos, members, count);
        ll total = 0;
        for (int c = 0; c < classes; c++) total += count[c];
        e[k] = (double)energy;
        f[k] = (double)total;
        m[k] = mean_of(idx, n);
    }
    return energy;
}

/* The inner loop of gates/g32_low_temperature.chain: `per` readings of the rejection-free kernel, each `step` attempts after the
   last; the sums of energy - ground and of the readings at `ground` for every bin. */
typedef int (*free_run)(int, int *, int *, int *, int *, int *, int *, int, double *, int *, int *, int *, int *, ll *, ll,
                        u64 *, u64 *, ll *, ll *, ll);

ll loop_free(free_run run, int n, int *nb, int *sect, int *idx, int *coord, int *frozen, int *zone, int zones, double *table,
             int *cls, int *pos, int *members, int *count, ll *time, u64 *clock, u64 *choice, ll *counts, ll energy, ll ground,
             ll step, ll per, ll bins, ll *total, ll *low)
{
    for (ll b = 0; b < bins; b++) {
        total[b] = low[b] = 0;
        for (ll k = 0; k < per; k++) {
            run(n, nb, sect, idx, coord, frozen, zone, zones, table, cls, pos, members, count, time, *time + step, clock, choice,
                counts, &energy, -(1LL << 62));
            total[b] += energy - ground;
            low[b] += energy == ground;
        }
    }
    return energy;
}
