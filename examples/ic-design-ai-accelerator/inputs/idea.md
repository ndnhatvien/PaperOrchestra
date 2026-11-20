# Research Idea: A 0.6V--0.9V Near-Threshold Systolic Tensor Processor in 28nm CMOS for Edge AI

## Problem Statement
Deploying deep neural network inference on edge devices requires sub-watt power envelopes. While near-threshold computing (NTC) dramatically reduces dynamic energy ($\propto V_{DD}^2$), operating silicon at supply voltages below $0.7\text{ V}$ introduces severe challenges: exponential sensitivity to process variation, heightened critical-path delay variation, and catastrophic throughput degradation. Existing domain-specific architectures either maintain high voltages ($>0.9\text{ V}$) sacrificing efficiency or employ aggressive scaling that causes timing faults and SRAM write failures.

## Core Hypothesis
We propose that by combining a dual-path error-resilient systolic MAC array with an asynchronous voltage-boosted level shifter and spatial sparsity gating, we can:
1. Safely scale operating voltage from nominal $0.9\text{ V}$ down to $0.65\text{ V}$ without incurring timing errors or frequency collapse.
2. Deliver up to $54.8\text{ TOPS/W}$ energy efficiency in standard 28-nm bulk CMOS, achieving a $2.2\times$ efficiency improvement over fixed-voltage systolic baselines.
3. Restrict total silicon core area to less than $0.45\text{ mm}^2$ while supporting reconfigurable INT8 and INT4 tensor precisions.

## Proposed Methodology (High-Level Technical Approach)
We introduce **TensoEdge**, a near-threshold tensor processor architecture:
1. **Compute Architecture**: An $8 \times 8$ 2D systolic array with heterogeneous precision PEs (processing elements).
2. **Circuit Innovations**:
   - *Replica Critical Path Timing Sensor*: Tracks PVT corner drifts and dynamically modulates clock gating.
   - *Split-Supply Low-Power SRAM*: Maintains memory retention at $0.8\text{ V}$ while logic computes at $0.65\text{ V}$.
   - *Transistor Sizing for NTC*: Custom cell library characterization optimized for near-threshold drive strength.
3. **Physical Implementation**: Synthesized in TSMC 28-nm HPM standard cell library using Synopsys Design Compiler and Cadence Innovus.

## Expected Contributions
1. Complete near-threshold circuit and physical layout methodology for robust low-voltage systolic tensor execution.
2. Measurement-proven PPA characterization across voltage scaling from $0.6\text{ V}$ to $0.9\text{ V}$.
3. A state-of-the-art comparison demonstrating superior energy efficiency against prior ISSCC/JSSC publications.
