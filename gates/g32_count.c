/* G32: number of states per energy level, found by flips from a start state.
 *
 * Depth-first search over all states of energy <= top.  The tiling is changed in place and every
 * flip is undone on the way back, so nothing is stored per state but its 128-bit name; the stack
 * holds the flipped vertices.  The flip and the energy are those of the shipped kernel.
 *
 * Name of a state.  Two stored tilings are one state when a shift carries one into the other.
 * From a root vertex the whole cell is walked breadth first, the edges of each vertex in the order
 * of their directions; the list of (index, set of edge directions, numbers of the neighbours) is
 * the same exactly for shifted copies.  Roots tried: the vertices of the rarest kind (index and
 * set of directions; ties by the smaller value), and the smallest list wins.  The name is a
 * 128-bit hash of that list: with 2e7 states the chance of any clash is about 1e-24. */
#include <stdlib.h>
#include <string.h>
#include "../src/sampler/fast/kernel.c"

#ifndef NMAX
#define NMAX 1024
#endif
typedef struct { uint64_t a, b; } Name;

static int walk(int n, const int32_t *nb, const int32_t *idx, const uint16_t *kind, int root, uint16_t *out) {
    static _Thread_local int32_t number[NMAX], order[NMAX];
    memset(number, -1, sizeof(int32_t) * n);
    int seen = 1, w = 0;
    order[0] = root; number[root] = 0;
    for (int k = 0; k < seen; k++) {
        int v = order[k];
        out[w++] = kind[v];
        for (int d = 0; d < 10; d++) {
            int u = nb[10 * v + d];
            if (u < 0) continue;
            if (number[u] < 0) { number[u] = seen; order[seen++] = u; }
            out[w++] = (uint16_t)number[u];
        }
    }
    return seen == n ? w : -1;
}

static inline uint64_t mix(uint64_t z) {
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

static Name name_of(int n, const int32_t *nb, const int32_t *idx) {
    static _Thread_local uint16_t kind[NMAX], one[11 * NMAX], best[11 * NMAX];
    static _Thread_local int count[4096];
    memset(count, 0, sizeof count);
    for (int v = 0; v < n; v++) {
        int m = 0;
        for (int d = 0; d < 10; d++) m |= (nb[10 * v + d] >= 0) << d;
        kind[v] = (uint16_t)((idx[v] - 1) * 1024 + m);
        count[kind[v]]++;
    }
    int rare = -1;
    for (int k = 0; k < 4096; k++)
        if (count[k] && (rare < 0 || count[k] < count[rare])) rare = k;
    int len = 0;
    for (int v = 0; v < n; v++) {
        if (kind[v] != rare) continue;
        int w = walk(n, nb, idx, kind, v, one);
        if (w < 0) abort();
        if (!len || memcmp(one, best, 2 * (size_t)w) < 0) { memcpy(best, one, 2 * (size_t)w); len = w; }
    }
    Name h = {0x9e3779b97f4a7c15ULL, 0xc2b2ae3d27d4eb4fULL};
    for (int k = 0; k < len; k++) {
        h.a = mix(h.a ^ (best[k] + 0x9e3779b97f4a7c15ULL * (uint64_t)(k + 1)));
        h.b = mix((h.b + best[k]) * 0xff51afd7ed558ccdULL + (uint64_t)k);
    }
    if (!h.a && !h.b) h.a = 1;
    return h;
}

typedef struct { Name *slot; uint64_t mask, used; } Set;

static int grow(Set *s) {
    uint64_t size = s->slot ? 2 * (s->mask + 1) : 1 << 16;
    Name *old = s->slot;
    uint64_t m = old ? s->mask + 1 : 0;
    s->slot = calloc(size, sizeof(Name));
    if (!s->slot) return 0;
    s->mask = size - 1;
    for (uint64_t k = 0; k < m; k++) {
        if (!old[k].a && !old[k].b) continue;
        uint64_t p = old[k].a & s->mask;
        while (s->slot[p].a || s->slot[p].b) p = (p + 1) & s->mask;
        s->slot[p] = old[k];
    }
    free(old);
    return 1;
}

/* 1 if the name is new */
static int insert(Set *s, Name x) {
    if (!s->slot || 10 * s->used > 7 * s->mask) if (!grow(s)) abort();
    uint64_t p = x.a & s->mask;
    while (s->slot[p].a || s->slot[p].b) {
        if (s->slot[p].a == x.a && s->slot[p].b == x.b) return 0;
        p = (p + 1) & s->mask;
    }
    s->slot[p] = x;
    s->used++;
    return 1;
}

/* Search from ``starts`` tilings (nb, idx and coord of start k begin at k * 10n, k * n, k * 5n) through every state of
 * energy <= top.  found[E] = states of energy E (room for top + 1); fresh[k] = states that start k
 * added.  Stops when more than ``limit`` states are known.  Returns 1 if the search is complete. */
int g32_count(int n, int starts, int32_t *nb, int32_t *idx, int32_t *coord, int top, long long limit,
              long long *found, long long *fresh) {
    typedef struct { int32_t v, next; } Frame;
    Set set = {0, 0, 0};
    long long room = 1 << 16, depth;
    Frame *stack = malloc(room * sizeof(Frame));
    int complete = 1;
    for (int e = 0; e <= top; e++) found[e] = 0;
    for (int s = 0; s < starts && complete; s++) {
        int32_t *b = nb + 10L * n * s, *i = idx + (long)n * s, *c = coord + 5L * n * s;
        int energy = (int)qc_total_energy(n, b, i);
        fresh[s] = 0;
        if (energy > top || !insert(&set, name_of(n, b, i))) continue;
        found[energy]++; fresh[s]++;
        depth = 0; stack[0].v = -1; stack[0].next = 0;
        while (depth >= 0) {
            Frame *f = &stack[depth];
            if (f->next == n) {                              /* all tried: step back */
                if (f->v >= 0) energy += qc_flip(b, i, c, f->v, 1);
                depth--;
                continue;
            }
            int v = f->next++;
            if (v == f->v) continue;                         /* the way back */
            int cost = qc_flip(b, i, c, v, 1);
            if (cost > 1000) continue;
            if (energy + cost > top || !insert(&set, name_of(n, b, i))) { qc_flip(b, i, c, v, 1); continue; }
            energy += cost;
            found[energy]++; fresh[s]++;
            if ((long long)set.used > limit) { complete = 0; break; }
            if (++depth == room) { room *= 2; stack = realloc(stack, room * sizeof(Frame)); if (!stack) abort(); }
            stack[depth].v = v; stack[depth].next = 0;
        }
    }
    free(stack); free(set.slot);
    return complete;
}
