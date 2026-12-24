# G8-7: run GenX multi-stage (pinned clone, its own Project.toml, HiGHS) on the case written by make_genx_ms_case.py and ALSO save
# the power-balance duals of every stage.
# Usage: julia --project=<GenX clone> scripts/genx_multistage/run_genx_ms.jl <genx case dir>
# Why: GenX v0.4.5 writes no prices.csv (nor revenue tables) in multi-stage mode. GenX's own run function is used unchanged; the
# only addition is a wrapper around its public `write_outputs(EP, path, setup, inputs)`, which the multi-stage runner calls once per
# stage with the solved stage model: the wrapper calls the original method, then writes
#   <results>/results_p<k>/power_balance_duals.csv       t, omega (hours the step stands for), raw dual of cPowerBalance per zone
#   <results>/results_p<k>/power_balance_duals_meta.txt  ParameterScale, stage, Myopic, OPEXMULT, discount factor, objective values
# Price in $/MWh = dual x S / (omega x M): S = 1000 with ParameterScale 1 (GenX's own rule in single-stage write_price), M = 1 in
# myopic mode and DF x OPEXMULT in DDP mode (the stage objective is DF x OPEXMULT x eObj + cost-to-go; conventions.md row 11).
# scripts/genx_multistage/summarize_ms.py applies it. No GenX code is copied (DECISIONS 1).
using GenX, HiGHS, JuMP, Pkg, Random

const WORLD0 = Base.get_world_counter()

function dump_duals(EP, path, setup, inputs)
    try
        T, Z = inputs["T"], inputs["Z"]
        omega = inputs["omega"]
        open(joinpath(path, "power_balance_duals.csv"), "w") do io
            println(io, "t,omega," * join(["dual_z$z" for z in 1:Z], ","))
            for t in 1:T
                println(io, t, ",", omega[t], ",", join([dual(EP[:cPowerBalance][t, z]) for z in 1:Z], ","))
            end
        end
        ms = get(setup, "MultiStageSettingsDict", Dict())
        cur = get(ms, "CurStage", 1)
        lens = get(ms, "StageLengths", [1])
        wacc = get(ms, "WACC", 0.0)
        myopic = get(ms, "Myopic", 1) == 1
        df = 1 / (1 + wacc)^(sum(lens[1:(cur - 1)]; init = 0))
        opexmult = get(inputs, "OPEXMULT", 1.0)
        open(joinpath(path, "power_balance_duals_meta.txt"), "w") do io
            println(io, "ParameterScale ", get(setup, "ParameterScale", 0))
            println(io, "CurStage ", cur)
            println(io, "Myopic ", myopic ? 1 : 0)
            println(io, "OPEXMULT ", opexmult)
            println(io, "DF ", df)
            println(io, "objective_multiplier ", myopic ? 1.0 : df * opexmult)
            println(io, "objective_value ", objective_value(EP))
            println(io, "eObj ", value(EP[:eObj]))
            if haskey(object_dictionary(EP), :vALPHA)
                println(io, "vALPHA ", value(EP[:vALPHA]))
            end
        end
    catch err
        @warn "dump_duals failed (GenX outputs are unaffected)" exception = (err, catch_backtrace())
    end
    return nothing
end

try
    ms = collect(methods(GenX.write_outputs))
    length(ms) == 1 || error("expected one GenX.write_outputs method, found $(length(ms))")
    types = ms[1].sig.parameters[2:end]
    length(types) == 4 || error("unexpected GenX.write_outputs signature $(ms[1].sig)")
    println("wrapping GenX.write_outputs", Tuple(types))
    @eval GenX function write_outputs(EP::$(types[1]), path::$(types[2]), setup::$(types[3]), inputs::$(types[4]))
        r = Base.invoke_in_world($WORLD0, GenX.write_outputs, EP, path, setup, inputs)
        Main.dump_duals(EP, path, setup, inputs)
        return r
    end
catch err          # the GenX run itself must not depend on the wrapper
    @warn "wrapping GenX.write_outputs failed: no duals will be saved" exception = (err, catch_backtrace())
end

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
