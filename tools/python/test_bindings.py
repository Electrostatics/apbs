"""Smoke tests for the installed APBS Python extension modules."""

import ast
import gc
from importlib import import_module
import math
from pathlib import Path
import sys
import tracemalloc

NOSH_MAXMOL = 20
NOSH_MAXCALC = 20
FORCE_INPUT = """read
    mol pqr pair.pqr
end
elec name pair
    mg-manual
    dime 17 17 17
    nlev 2
    grid 1.0 1.0 1.0
    gcent mol 1
    mol 1
    lpbe
    bcfl mdh
    ion 1 0.150 2.0
    ion -1 0.150 2.0
    pdie 2.0
    sdie 78.54
    chgm spl2
    srfm spl2
    sdens 10.0
    srad 1.4
    swin 0.3
    temp 298.15
    gamma 0.105
    calcenergy total
    calcforce comps
end
quit
"""


def load_example_input():
    """Load the input string without executing the legacy driver."""
    source = Path(__file__).with_name("noinput.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(
            isinstance(target, ast.Name) and target.id == "INPUT"
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise RuntimeError("Could not find INPUT in noinput.py")


def assert_get_forces_no_leak(apbslib, aforce, alist, natoms, iterations=500):
    """Check getForces output shape and confirm repeated calls do not leak."""
    first = apbslib.getForces(aforce, alist)
    assert set(first.keys()) == {"qf", "db", "ib"}
    for key in ("qf", "db", "ib"):
        entries = first[key]
        assert len(entries) == natoms
        for vec in entries:
            assert len(vec) == 3
            assert all(isinstance(v, float) and math.isfinite(v) for v in vec)
    assert apbslib.getForces(aforce, alist) == first
    del first

    for _ in range(10):
        apbslib.getForces(aforce, alist)

    sample = apbslib.getForces(aforce, alist)
    qf = sample["qf"]
    db = sample["db"]
    ib = sample["ib"]
    del sample
    qf_rc = sys.getrefcount(qf)
    db_rc = sys.getrefcount(db)
    ib_rc = sys.getrefcount(ib)
    assert qf_rc == 2, f"getForces leaked qf list reference: rc={qf_rc}"
    assert db_rc == 2, f"getForces leaked db list reference: rc={db_rc}"
    assert ib_rc == 2, f"getForces leaked ib list reference: rc={ib_rc}"
    del qf, db, ib

    _ = 0
    gc.collect()
    tracemalloc.start()
    try:
        gc_before = len(gc.get_objects())
        mem_before, _ = tracemalloc.get_traced_memory()
        for _ in range(iterations):
            res = apbslib.getForces(aforce, alist)
            del res
        gc.collect()
        gc_after = len(gc.get_objects())
        mem_after, _ = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    gc_delta = gc_after - gc_before
    mem_delta = mem_after - mem_before
    assert gc_delta <= 0, (
        f"getForces leaked GC objects (natoms={natoms}): delta={gc_delta}"
    )
    assert mem_delta < 1024, (
        f"getForces leaked memory (natoms={natoms}): delta={mem_delta} bytes"
    )


def test_get_forces_refcounts(apbslib):
    """Run getForces on both populated and empty atom lists."""
    apbslib.startVio()
    com = apbslib.Vcom_ctor(1)
    mem = apbslib.Vmem_ctor("test_bindings")
    nosh = apbslib.NOsh_ctor(apbslib.Vcom_rank(com), apbslib.Vcom_size(com))
    alist = apbslib.new_valist(NOSH_MAXMOL)
    diel_x = apbslib.new_gridlist(NOSH_MAXMOL)
    diel_y = apbslib.new_gridlist(NOSH_MAXMOL)
    diel_z = apbslib.new_gridlist(NOSH_MAXMOL)
    kappa = apbslib.new_gridlist(NOSH_MAXMOL)
    charge = apbslib.new_gridlist(NOSH_MAXMOL)
    pot = apbslib.new_gridlist(NOSH_MAXMOL)
    pbe = apbslib.new_pbelist(NOSH_MAXMOL)
    pmg = apbslib.new_pmglist(NOSH_MAXMOL)
    pmgp = apbslib.new_pmgplist(NOSH_MAXMOL)
    real_center = apbslib.double_array(3)
    nforce = apbslib.int_array(NOSH_MAXCALC)
    atomforce = apbslib.new_atomforcelist(NOSH_MAXCALC)
    initialized = False
    forces_computed = False
    try:
        assert apbslib.parseInputFromString(nosh, FORCE_INPUT) == 1
        my_alist = apbslib.make_Valist(alist, 0)
        apbslib.Valist_load(
            my_alist,
            2,
            [0.0, 1.5],
            [0.0, 0.3],
            [0.0, -0.2],
            [1.0, -1.0],
            [1.5, 1.5],
        )
        assert apbslib.NOsh_setupElecCalc(nosh, alist) == 1
        assert apbslib.loadDielMaps(nosh, diel_x, diel_y, diel_z) == 1
        assert apbslib.loadKappaMaps(nosh, kappa) == 1
        assert apbslib.loadChargeMaps(nosh, charge) == 1
        assert apbslib.loadPotMaps(nosh, pot) == 1
        calc = apbslib.NOsh_getCalc(nosh, 0)
        assert (
            apbslib.initMG(
                0,
                nosh,
                calc.mgparm,
                calc.pbeparm,
                real_center,
                pbe,
                alist,
                diel_x,
                diel_y,
                diel_z,
                kappa,
                charge,
                pmgp,
                pmg,
                pot,
            )
            == 1
        )
        initialized = True
        this_pmg = apbslib.get_Vpmg(pmg, 0)
        assert apbslib.solveMG(nosh, this_pmg, calc.mgparm.type) == 1
        assert apbslib.setPartMG(nosh, calc.mgparm, this_pmg) == 1
        apbslib.energyMG(nosh, 0, this_pmg, 0, 0.0, 0.0, 0.0, 0.0)
        aforce = apbslib.get_AtomForce(atomforce, 0)
        doforce = apbslib.wrap_forceMG(
            mem,
            nosh,
            calc.pbeparm,
            calc.mgparm,
            this_pmg,
            aforce,
            alist,
            nforce,
            0,
        )
        assert doforce == 2
        forces_computed = True
        assert_get_forces_no_leak(apbslib, aforce, my_alist, 2)
    finally:
        if forces_computed:
            apbslib.killForce(mem, nosh, nforce, atomforce)
        apbslib.killEnergy()
        if initialized:
            apbslib.killMG(nosh, pbe, pmgp, pmg)
        apbslib.killChargeMaps(nosh, charge)
        apbslib.killPotMaps(nosh, pot)
        apbslib.killKappaMaps(nosh, kappa)
        apbslib.killDielMaps(nosh, diel_x, diel_y, diel_z)
        apbslib.killMolecules(nosh, alist)
        apbslib.delete_Nosh(nosh)
        apbslib.delete_double_array(real_center)
        apbslib.delete_int_array(nforce)
        apbslib.delete_atomforcelist(atomforce)
        apbslib.delete_valist(alist)
        apbslib.delete_gridlist(diel_x)
        apbslib.delete_gridlist(diel_y)
        apbslib.delete_gridlist(diel_z)
        apbslib.delete_gridlist(kappa)
        apbslib.delete_gridlist(charge)
        apbslib.delete_gridlist(pot)
        apbslib.delete_pmglist(pmg)
        apbslib.delete_pmgplist(pmgp)
        apbslib.delete_pbelist(pbe)
        apbslib.delete_Com(com)
        apbslib.delete_Mem(mem)

    empty_alist = apbslib.Valist()
    empty_forces = apbslib.new_atomforcelist(1)
    try:
        assert_get_forces_no_leak(apbslib, empty_forces, empty_alist, 0)
    finally:
        apbslib.delete_atomforcelist(empty_forces)


def main():
    """Parse the same APBS input through both binding implementations."""
    apbs = import_module("apbs")
    apbslib = import_module("apbslib")
    input_text = load_example_input()

    legacy_nosh = apbslib.NOsh_ctor(0, 1)
    try:
        assert apbslib.parseInputFromString(legacy_nosh, input_text) == 1
    finally:
        apbslib.delete_Nosh(legacy_nosh)

    modern_nosh = apbs.NOsh()
    assert modern_nosh.parseInputFromString(input_text) == 1

    test_get_forces_refcounts(apbslib)


if __name__ == "__main__":
    main()
