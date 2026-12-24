# Reference runs

`reference.json` holds 80 points from each of the nine models in `src/phys/lib.mo`, worked out by OpenModelica 1.27.2 with its own solver (DASSL, tolerance 1e-9). `tests/phys/agree.test.ts` runs the same models in Rumoca and compares.

OpenModelica and Rumoca share no code. If both read the same equations and land on the same curve, a mistake in the solver is very unlikely. A mistake in the equations is still possible, and that is what `tests/phys/exact.test.ts` is for: it compares with answers worked out on paper.

`Proof.mo` gives the five live models their inputs. To make the file again: load `lib.mo` and `Proof.mo` in OpenModelica, simulate `Proof.TConveyor` (4 s), `TPumpTank` (10 s), `TCylinder` (1.4 s), `TVessel` (8 s), `TBlock` (60 s), and `DryRun.SsrWave` (0.1 s), `CoilWave` (0.08 s), `InrushWave` (0.1 s), `MotorWave` (0.5 s).
