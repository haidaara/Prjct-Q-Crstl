/* G36P: the plateau of a stuck tiling. Breadth first over all tilings that moves of no cost reach; every flip of every one of them is tried, and
 * the moves that lower the energy are counted. The name of a state, the table of names and the flip are those of g32_count.c.
 * Kept per state: the state it was found from and the flipped vertex; the tiling is walked from one state to the next along this tree. */
#include "g32_count.c"

typedef struct { int32_t from, v, depth; } Node;

/* Turns the tiling of state ``a`` into that of state ``b``. */
static void go(const Node *t, int64_t a, int64_t b, int32_t *nb, int32_t *idx, int32_t *coord, int32_t *way) {
    int m = 0;
    while (a != b) {
        if (t[a].depth >= t[b].depth) { if (qc_flip(nb, idx, coord, t[a].v, 1) != 0) abort(); a = t[a].from; }
        else { way[m++] = t[b].v; b = t[b].from; }
    }
    while (m--) if (qc_flip(nb, idx, coord, way[m], 1) != 0) abort();
}

/* Number of states (at most ``limit``); lowering[0] = moves found that lower the energy, lowering[1] = position of the first state that has one, or -1;
 * steps = largest distance in moves; complete = 1 if the list ended by itself. Stops at the first lowering move if ``stop``. The arrays return as given. */
long long g36p_plateau(int n, int32_t *nb, int32_t *idx, int32_t *coord, long long limit, int stop, long long *lowering, int *steps, int *complete) {
    long long seen = 1, k;
    Node *t = malloc(sizeof(Node) * limit);
    int32_t *way = malloc(sizeof(int32_t) * limit);
    Set set = {0, 0, 0};
    if (!t || !way) abort();
    t[0].from = -1; t[0].v = -1; t[0].depth = 0;
    lowering[0] = 0; lowering[1] = -1; *complete = 1;
    insert(&set, name_of(n, nb, idx));
    int64_t at = 0;
    for (k = 0; k < seen; k++) {
        go(t, at, k, nb, idx, coord, way);
        at = k; *steps = t[k].depth;
        for (int v = 0; v < n; v++) {
            int cost = qc_flip(nb, idx, coord, v, 1);
            if (cost > 1000) continue;                                     /* no flip here */
            if (cost < 0) { if (lowering[1] < 0) lowering[1] = k; lowering[0]++; }
            else if (cost == 0 && insert(&set, name_of(n, nb, idx))) {
                if (seen == limit) *complete = 0;
                else { t[seen].from = (int32_t)k; t[seen].v = v; t[seen++].depth = t[k].depth + 1; }
            }
            qc_flip(nb, idx, coord, v, 1);
            if (!*complete || (stop && lowering[0])) { *complete = 0; goto end; }
        }
    }
end:
    go(t, at, 0, nb, idx, coord, way);
    free(t); free(way); free(set.slot);
    return seen;
}
