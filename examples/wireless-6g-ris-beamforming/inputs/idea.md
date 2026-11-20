# Research Idea: Energy-Efficient RIS-Assisted Multi-User Beamforming for 6G Sub-THz Communications

## Problem Statement
The upcoming 6th Generation (6G) wireless networks target sub-terahertz (sub-THz) bands (100–300 GHz) to deliver ultra-high data rates exceeding 100 Gbps. However, sub-THz signals suffer from severe atmospheric absorption, extreme molecular path loss, and high vulnerability to blockage. While Reconfigurable Intelligent Surfaces (RIS) offer a cost-effective paradigm to establish smart virtual line-of-sight (LoS) links, conventional continuous phase-shift optimization suffers from prohibitive computational complexity $\mathcal{O}(M^3)$ and impractically high power consumption at the RIS controller when scaled to thousands of meta-elements.

## Core Hypothesis
We hypothesize that by coupling a fractional-programming (FP) active precoder at the base station (BS) with an alternating direction method of multipliers (ADMM) discrete-phase passive beamformer at the RIS, we can:
1. Achieve within 96% of the theoretical continuous-phase upper bound while restricting hardware phase shifts to low-resolution 2-bit quantization ($0, \pi/2, \pi, 3\pi/2$).
2. Reduce overall execution runtime by more than $75\%$ compared to semi-definite relaxation (SDR) and manifold optimization baselines.
3. Improve system energy efficiency (bits/Joule) by over $2.3\times$ due to reduced RF chain hardware overhead.

## Proposed Methodology (High-Level Technical Approach)
We propose a low-complexity dual-timescale hybrid optimization framework:
1. **System & Channel Model**: We model a downlink multi-user MISO sub-THz network where a BS equipped with $M=64$ antennas serves $K=8$ single-antenna users via an $N=256$-element RIS. The channel incorporates extended Saleh-Valenzuela clustered sub-THz spatial characteristics.
2. **Problem Formulation**: Maximize the weighted sum-rate subject to BS maximum transmit power $P_{\max}$ and discrete unit-modulus RIS reflection constraints.
3. **Decoupled Optimization**:
   - *Active Beamformer*: Solved via closed-form quadratic transform of fractional programming.
   - *Passive Phase Shifts*: Solved via penalty ADMM with closed-form projection onto the 2-bit discrete phase set.
4. **Convergence Guarantee**: Mathematically prove convergence to a stationary Karush-Kuhn-Tucker (KKT) point.

## Expected Contributions
1. A realistic sub-THz channel and 2-bit discrete RIS hardware impairment model.
2. An efficient FP-ADMM algorithmic framework eliminating matrix inversion bottlenecks.
3. Extensive simulation showing over $40\%$ spectral efficiency gain in deep non-LoS scenarios over unassisted baselines.
