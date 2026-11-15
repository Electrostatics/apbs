/**
 * @file    pmg_opprol_test.c
 * @brief   Unit tests for the operator-based 7-point prolongation (mgprol = 1)
 *
 * VbuildPb_op7 must fill the prolongation stencil at every interior coarse
 * point (ii, jj, kk = 2 .. n-1 in 1-based indexing).  For a constant
 * coefficient operator without a Helmholtz term, the operator-based
 * weights must reduce to the trilinear weights.
 */

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "apbscfg.h"
#include "generic/vhal.h"
#include "maloc/maloc.h"
#include "pmgc/buildPd.h"

#define NSTENCIL 27

static unsigned long rng_state = 0x2545f491UL;

static double next_unit_val(void) {
    rng_state = (rng_state * 1664525UL + 1013904223UL) & 0xffffffffUL;
    return (double)rng_state / 4294967296.0;
}

/* Fill a 7-point operator (oC, oE, oN, uC) with positive couplings and a
 * diagonal that is the sum of the six couplings plus a Helmholtz term. */
static void fill_op7(int nx, int ny, int nz, double *ac,
                     int constant, double helmholtz) {
    size_t n = (size_t)nx * (size_t)ny * (size_t)nz;
    double *oC = ac;
    double *oE = ac + n;
    double *oN = ac + 2 * n;
    double *uC = ac + 3 * n;
    int i, j, k;

    for (k = 0; k < nz; k++) {
        for (j = 0; j < ny; j++) {
            for (i = 0; i < nx; i++) {
                size_t u = ((size_t)k * ny + j) * nx + i;
                if (constant) {
                    oE[u] = 1.0;
                    oN[u] = 1.0;
                    uC[u] = 1.0;
                } else {
                    /* Mimic a 2 / 78.54 dielectric jump. */
                    oE[u] = (next_unit_val() < 0.5) ? 2.0 : 78.54;
                    oN[u] = (next_unit_val() < 0.5) ? 2.0 : 78.54;
                    uC[u] = (next_unit_val() < 0.5) ? 2.0 : 78.54;
                }
            }
        }
    }
    for (k = 0; k < nz; k++) {
        for (j = 0; j < ny; j++) {
            for (i = 0; i < nx; i++) {
                size_t u = ((size_t)k * ny + j) * nx + i;
                double s = oE[u] + oN[u] + uC[u];
                if (i > 0) s += oE[u - 1];
                if (j > 0) s += oN[u - nx];
                if (k > 0) s += uC[u - (size_t)nx * ny];
                oC[u] = s + helmholtz;
            }
        }
    }
}

static int test_op7(int nxf, int nyf, int nzf, int constant) {
    int nxc = (nxf - 1) / 2 + 1;
    int nyc = (nyf - 1) / 2 + 1;
    int nzc = (nzf - 1) / 2 + 1;
    size_t nf = (size_t)nxf * (size_t)nyf * (size_t)nzf;
    size_t nc = (size_t)nxc * (size_t)nyc * (size_t)nzc;
    int ipc[100];
    double rpc[100];
    double *ac, *pc, *pc_tri, *xf, *yf, *zf;
    int ii, jj, kk, s, ok = 1;

    ac = (double *)calloc(14 * nf, sizeof(double));
    pc = (double *)malloc(NSTENCIL * nc * sizeof(double));
    pc_tri = (double *)calloc(NSTENCIL * nc, sizeof(double));
    xf = (double *)calloc((size_t)nxf, sizeof(double));
    yf = (double *)calloc((size_t)nyf, sizeof(double));
    zf = (double *)calloc((size_t)nzf, sizeof(double));
    VASSERT(ac != NULL && pc != NULL && pc_tri != NULL
            && xf != NULL && yf != NULL && zf != NULL);

    memset(ipc, 0, sizeof(ipc));
    memset(rpc, 0, sizeof(rpc));
    ipc[10] = 7; /* VAT(ipc, 11): number of stencil diagonals */

    /* Poison the output so any coefficient left unset is detected. */
    for (size_t idx = 0; idx < NSTENCIL * nc; idx++) pc[idx] = NAN;

    fill_op7(nxf, nyf, nzf, ac, constant, constant ? 0.0 : 0.5);
    VbuildP_op7(&nxf, &nyf, &nzf, &nxc, &nyc, &nzc, ipc, rpc, ac, pc);
    if (constant) {
        VbuildP_trilin(&nxf, &nyf, &nzf, &nxc, &nyc, &nzc, pc_tri,
                       xf, yf, zf);
    }

    for (kk = 2; kk <= nzc - 1 && ok; kk++) {
        for (jj = 2; jj <= nyc - 1 && ok; jj++) {
            for (ii = 2; ii <= nxc - 1 && ok; ii++) {
                size_t u = ((size_t)(kk - 1) * nyc + (jj - 1)) * nxc + (ii - 1);
                for (s = 0; s < NSTENCIL; s++) {
                    double v = pc[s * nc + u];
                    if (!isfinite(v) || v < 0.0 || v > 1.0) {
                        fprintf(stderr,
                                "FAIL: op7 (%d,%d,%d) %s: stencil %d at "
                                "coarse (%d,%d,%d) = %g\n",
                                nxf, nyf, nzf,
                                constant ? "constant" : "jump",
                                s + 1, ii, jj, kk, v);
                        ok = 0;
                        break;
                    }
                    if (constant && fabs(v - pc_tri[s * nc + u]) > 1e-14) {
                        fprintf(stderr,
                                "FAIL: op7 (%d,%d,%d) constant: stencil %d at "
                                "coarse (%d,%d,%d) = %.17g, trilinear %.17g\n",
                                nxf, nyf, nzf, s + 1, ii, jj, kk,
                                v, pc_tri[s * nc + u]);
                        ok = 0;
                        break;
                    }
                }
            }
        }
    }

    free(ac);
    free(pc);
    free(pc_tri);
    free(xf);
    free(yf);
    free(zf);
    return ok;
}

int main(void) {
    int shapes[3][3] = {
        {9, 9, 9},
        {17, 17, 17},
        {33, 17, 25}
    };
    int s;

    for (s = 0; s < 3; s++) {
        if (!test_op7(shapes[s][0], shapes[s][1], shapes[s][2], 1)) return 1;
        if (!test_op7(shapes[s][0], shapes[s][1], shapes[s][2], 0)) return 1;
    }
    printf("pmg_opprol_test: all tests passed.\n");
    return 0;
}
