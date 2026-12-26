/* The reading loop of gates/chain_loop.c (loop_plain) with the width W2 = (1/N) sum |h - mean h|^2 of the vertices' perpendicular coordinates h = coord . columns in place of the flippable
 * places and the mean index.  The kernel of src/sampler/fast makes every move; its function is passed in as a pointer. */
typedef long long ll;
typedef unsigned long long u64;
typedef ll (*plain_run)(int, int *, int *, int *, double *, ll, u64 *, u64 *, ll *, ll);

ll loop_width(plain_run run, int n, int *nb, int *idx, int *coord, double *pacc, u64 *pick, u64 *accept, ll *counts, const double *columns, ll energy, ll every, ll samples, double *e,
              double *w)
{
    for (ll k = 0; k < samples; k++) {
        double x = 0, y = 0, square = 0;
        energy = run(n, nb, idx, coord, pacc, every * n, pick, accept, counts, energy);
        for (int v = 0; v < n; v++) {
            double a = 0, b = 0;
            for (int c = 0; c < 5; c++) {                              /* from vertex 0, in whole numbers: in a long run all coordinates walk away together and the square of */
                const double d = coord[5 * v + c] - coord[c];          /* their mean would eat the digits of the width (first run, 21:01 UTC: 1.6e-12 off) */
                a += d * columns[2 * c]; b += d * columns[2 * c + 1];
            }
            x += a; y += b; square += a * a + b * b;
        }
        e[k] = (double)energy;
        w[k] = (square - (x * x + y * y) / n) / n;
    }
    return energy;
}
