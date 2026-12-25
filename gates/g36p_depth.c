/* G36P, follow-up: the way out of a trap. Breadth first over all tilings that flips reach without standing more than ``rise`` above the energy of the trap, until one is met that lies
 * below it. State names, table and flip as in g32_count.c; the walk along the tree is that of g36p_plateau.c, which allows moves of no cost only, for moves of any cost. */
#include "g36p_plateau.c"

static void turn(const Node *t, int64_t a, int64_t b, int32_t *nb, int32_t *idx, int32_t *coord, int32_t *way) {
    int m = 0;
    while (a != b) {
        if (t[a].depth >= t[b].depth) { if (qc_flip(nb, idx, coord, t[a].v, 1) > 1000) abort(); a = t[a].from; }
        else { way[m++] = t[b].v; b = t[b].from; }
    }
    while (m--) if (qc_flip(nb, idx, coord, way[m], 1) > 1000) abort();
}

/* Tilings seen (at most ``limit``). *length = flips of the way to the first tiling below the trap, or -1; way[] = its vertices; *complete = 1 if every tiling within ``rise`` was seen and
 * none lies below. The first one met is one of the nearest. The arrays return as given. */
long long g36p_way_out(int n, int32_t *nb, int32_t *idx, int32_t *coord, int rise, long long limit, int32_t *out, int room, int *length, int *complete) {
    long long seen = 1, k;
    Node *t = malloc(sizeof(Node) * limit);
    int32_t *way = malloc(sizeof(int32_t) * limit), *above = malloc(sizeof(int32_t) * limit);
    Set set = {0, 0, 0};
    if (!t || !way || !above) abort();
    t[0].from = -1; t[0].v = -1; t[0].depth = 0; above[0] = 0;
    *length = -1; *complete = 1;
    insert(&set, name_of(n, nb, idx));
    int64_t at = 0;
    for (k = 0; k < seen; k++) {
        turn(t, at, k, nb, idx, coord, way);
        at = k;
        for (int v = 0; v < n; v++) {
            int cost = qc_flip(nb, idx, coord, v, 1);
            if (cost > 1000) continue;
            if (above[k] + cost < 0) {
                int m = t[k].depth + 1;
                *length = m;
                if (m <= room) { out[m - 1] = v; for (int64_t a = k; a > 0; a = t[a].from) out[--m - 1] = t[a].v; }
                qc_flip(nb, idx, coord, v, 1);
                *complete = 0;
                goto end;
            }
            if (above[k] + cost <= rise && insert(&set, name_of(n, nb, idx))) {
                if (seen == limit) *complete = 0;
                else { t[seen].from = (int32_t)k; t[seen].v = v; above[seen] = above[k] + cost; t[seen++].depth = t[k].depth + 1; }
            }
            qc_flip(nb, idx, coord, v, 1);
            if (!*complete) goto end;
        }
    }
end:
    turn(t, at, 0, nb, idx, coord, way);
    free(t); free(way); free(above); free(set.slot);
    return seen;
}
