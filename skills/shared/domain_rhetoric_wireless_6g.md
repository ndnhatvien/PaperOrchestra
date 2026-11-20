# Domain Rhetoric Pack: Wireless Communications & 6G

Rhetorical templates, mathematical conventions, and structural patterns for research papers in **Wireless Communications, Signal Processing, and 6G Networks** (targeted at IEEE JSAC, IEEE TWC, IEEE TCOM, IEEE TSP, IEEE GLOBECOM, IEEE ICC).

---

## 1. Mathematical Notation Standard (IEEE Style)

Every paper in wireless communications and 6G MUST strictly enforce consistent mathematical typography:
- **Scalars**: Light-italic lower/upper case: $s, p_k, \sigma^2, \gamma$.
- **Vectors**: Bold lowercase: $\mathbf{h}_k \in \mathbb{C}^{M \times 1}$, $\mathbf{x}$, $\mathbf{w}_k$.
- **Matrices**: Bold uppercase: $\mathbf{H} \in \mathbb{C}^{N \times M}$, $\mathbf{W}$, covariance $\mathbf{R}$.
- **Sets and Spaces**: Calligraphic font: $\mathcal{K} = \{1, \dots, K\}$, $\mathcal{S}$.
- **Operators**:
  - Transpose: $\mathbf{x}^T$, Conjugate Transpose (Hermitian): $\mathbf{H}^H$.
  - Trace: $\mathrm{Tr}(\mathbf{W})$, Determinant: $\det(\mathbf{A})$.
  - Expectation: $\mathbb{E}[\cdot]$, Real part: $\Re\{\cdot\}$, Imaginary part: $\Im\{\cdot\}$.
  - Frobenius norm: $\|\mathbf{H}\|_F$, Euclidean norm: $\|\mathbf{x}\|_2$.
  - Statistical distribution: Complex Gaussian $\mathcal{CN}(\bm{\mu}, \mathbf{\Sigma})$.

---

## 2. Standard Section Blueprints for Wireless & 6G

### Section I: Introduction
Follow the **5-step chain**:
1. **6G Context & Problem Statement**: Ground the paper in 6G requirements (e.g., extreme data rates > 100 Gbps, sub-millisecond latency, Terahertz/mmWave frequencies, massive connectivity, ultra-low energy, RIS/IRS-assisted channels, or ISAC - integrated sensing and communication).
2. **Technical Bottleneck / Research Gap**: Why existing 5G methods, conventional beamforming, or standard convex optimization fail (e.g., severe path loss, prohibitive computational complexity $\mathcal{O}(M^3)$, non-convex coupled variables, imperfect CSI).
3. **Prior Art & Their Limitations**: Briefly group prior works into 2-3 categories and highlight what remained unaddressed.
4. **Key Contributions (Bulleted)**: Enumerate exactly 3-4 concrete contributions:
   - *Contribution 1 (Modeling)*: Formulated a unified transmission/channel model accounting for practical hardware impairments/spatial correlation.
   - *Contribution 2 (Algorithmic / Analytical)*: Developed a low-complexity optimization framework (e.g., Fractional Programming, ADMM, SCA, or DRL-based precoding) with proven convergence.
   - *Contribution 3 (Performance Guarantee)*: Theoretical closed-form outage probability / upper-bound derivation.
   - *Contribution 4 (Empirical Validation)*: Numerical results showing $X\%$ sum-rate improvement or $Y\%$ energy reduction compared to baseline benchmarks.
5. **Paper Organization & Notation Paragraph**: Standard closing paragraph explaining organization and notation conventions.

---

### Section II: System Model and Problem Formulation
The backbone of theoretical rigor.
1. **Scenario & Architecture**: Describe BS, RIS/IRS elements, UEs, coordinate frames, channel coherence block.
2. **Channel & Signal Transmission Model**:
   $$\mathbf{y}_k = \mathbf{h}_k^H \mathbf{w}_k s_k + \sum_{j \neq k} \mathbf{h}_k^H \mathbf{w}_j s_j + n_k$$
   Define the Signal-to-Interference-plus-Noise Ratio (SINR):
   $$\mathrm{SINR}_k = \frac{|\mathbf{h}_k^H \mathbf{w}_k|^2}{\sum_{j \neq k} |\mathbf{h}_k^H \mathbf{w}_j|^2 + \sigma_k^2}$$
3. **Achievable Sum-Rate / Energy Efficiency Definition**:
   $$R_k = B \log_2(1 + \mathrm{SINR}_k), \quad \eta_{\mathrm{EE}} = \frac{\sum_{k} R_k}{P_{\mathrm{total}}}$$
4. **Optimization Problem Formulation**:
   Formulate as standard optimization problem with labeled objective and constraints:
   $$\begin{aligned}
   (\mathcal{P}_1): \quad \max_{\{\mathbf{w}_k\}, \bm{\Theta}} \quad & \sum_{k \in \mathcal{K}} R_k \\
   \text{s.t.} \quad & \sum_{k \in \mathcal{K}} \|\mathbf{w}_k\|^2 \le P_{\max}, \quad (\text{Transmit power constraint}) \\
   & |\theta_m| = 1, \quad \forall m \in \mathcal{M}, \quad (\text{Unit-modulus RIS constraint}) \\
   & R_k \ge R_{\min}, \quad \forall k \in \mathcal{K}. \quad (\text{QoS constraint})
   \end{aligned}$$
5. **Non-Convexity Analysis**: State explicitly why $(\mathcal{P}_1)$ is NP-hard or non-convex (coupling of transmit beamformer and phase shifts, non-convex objective).

---

### Section III: Proposed Optimization Algorithm / Framework
1. **Problem Transformation & Decomposition**:
   - Equivalent reformulations (e.g., WMMSE, Fractional Programming via Quadratic Transform, Dinkelbach algorithm).
   - Alternating Optimization (AO) or Block Coordinate Descent (BCD).
2. **Subproblem Derivation**:
   - Subproblem 1: Active Beamforming optimization given fixed phase shifts (Closed-form or SOCP/SDP).
   - Subproblem 2: Passive Beamforming / Phase Shift optimization given fixed transmit weights.
3. **Algorithm Pseudo-code Block**:
   Must include an `algorithm` environment with inputs, outputs, convergence threshold $\epsilon$, and iteration loop.
4. **Computational Complexity & Convergence Analysis**:
   Provide Big-$\mathcal{O}$ analysis of each subproblem and total iterations: $\mathcal{O}(I_{\max} (K M^3 + N^{3.5}))$.

---

### Section IV: Numerical Results and Discussion
1. **Simulation Setup Table**: Carrier frequency ($f_c$), Bandwidth ($B$), Noise power spectral density ($N_0$), Path loss exponent, Rician $K$-factor, Transmit power ($P_{\max}$).
2. **Baseline Benchmarks**:
   - Benchmark 1: Random phase shift / Unassisted system.
   - Benchmark 2: Upper bound (Genie-aided / Perfect CSI).
   - Benchmark 3: Traditional heuristic (SDR / Zero-Forcing).
3. **Key Visuals**:
   - Fig 1: Achievable Sum-Rate vs Transmit Power $P_{\max}$ (dBm).
   - Fig 2: Energy Efficiency vs Number of Antennas / RIS elements $M$.
   - Fig 3: Convergence trajectory (Objective value vs Iteration index).
   - Fig 4: Cumulative Distribution Function (CDF) of user data rates.
4. **Takeaway Sentences**: Explicitly highlight percentage gains over baselines under high and low SNR regimes.

---

### Section V: Conclusion
- Summary of the proposed transmission scheme and algorithm.
- Key quantitative gain achieved.
- 1-2 open issues for future 6G work (e.g., discrete phase shift hardware limitations, near-field spherical wave effects, mobility tracking).
