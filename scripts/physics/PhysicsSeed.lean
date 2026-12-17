import PhysicsSeed.VectorCalculus
import PhysicsSeed.MaxwellElectromagnetism
import PhysicsSeed.PhyslibSpace
import PhysicsSeed.PhyslibElectromagnetism
import PhysicsSeed.ClassicalMechanics
import PhysicsSeed.QuantumInfo
import PhysicsSeed.DimensionalAnalysis

/-!
# Physics seed set for the Lean training dataset

Training-safe seed library. **No `sorry` in this library** (enforced by
`scripts/physics/check-no-sorry.sh`). Conjectures and eval-only statements live in the
separate `PhysicsConjectures` library and are never mixed into `data/sft`.

Task families covered: `vector-calculus-identities` (MaxwellLean + Physlib `Space`),
`maxwell-1865-vs-modern`, `charge-conservation`, `poynting-energy`, `wave-equations`,
`gauge-theory`, `scalar-field-no-go`, `classical-mechanics`, `quantum-info`,
`dimensional-analysis`.

See `docs/physics.md` for the lane report and `data/samples/physics.jsonl` for the
machine-readable sample records.
-/