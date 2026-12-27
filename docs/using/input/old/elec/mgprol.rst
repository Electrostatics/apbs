.. _mgprol:

mgprol
======

Select the prolongation (coarse-to-fine interpolation) operator used by the multigrid solver in :ref:`mgauto`, :ref:`mgmanual`, and :ref:`mgpara` calculations.
This keyword is optional.
The syntax is:

.. code-block:: bash

   mgprol { type }

where ``type`` is one of:

``trilinear``
  Trilinear interpolation with fixed geometric weights (default).
  This was the only working option in earlier APBS versions and remains the default, so it reproduces older results exactly.

``operator``
  Operator-based prolongation.
  The interpolation weights are derived from the discretized operator, so coarse-grid corrections respect the jump in dielectric coefficient at the molecular surface.
  This typically reduces the number of multigrid iterations by a factor of two or more on large grids.

Both settings converge to the same solution within the solver tolerance (see :ref:`etol`).
The selected operator is reported as ``Multigrid prolongation`` in the calculation summary.
