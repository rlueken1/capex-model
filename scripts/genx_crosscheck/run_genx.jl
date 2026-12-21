# G6-7b: run GenX (pinned clone, its own Project.toml) with HiGHS on the case written by make_genx_case.py.
# Usage: julia --project=<GenX clone> scripts/genx_crosscheck/run_genx.jl <genx case dir>
# Writes <case>/results/ (GenX outputs) and <case>/run_info.txt (versions, wall time). No GenX code is copied here.
# The RNG is seeded because GenX's time-domain reduction (native mode, G6-7c) draws random k-means starts; without TDR it has no effect.
using GenX, HiGHS, Pkg, Random

case = abspath(ARGS[1])
Random.seed!(0)
t0 = time()
run_genx_case!(case, HiGHS.Optimizer)
wall = time() - t0
open(joinpath(case, "run_info.txt"), "w") do io
    println(io, "julia ", VERSION)
    println(io, "wall_s ", round(wall; digits = 1), " (includes model build and output writing)")
    for (_, d) in Pkg.dependencies()
        if d.name in ("GenX", "HiGHS", "HiGHS_jll", "JuMP", "MathOptInterface")
            println(io, d.name, " ", d.version)
        end
    end
end
println("GenX done in ", round(wall; digits = 1), " s")
