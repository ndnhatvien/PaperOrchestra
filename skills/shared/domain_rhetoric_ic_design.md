# Domain Rhetoric Pack: Integrated Circuit (IC) Design & VLSI

Rhetorical templates, hardware metric standards, and structural patterns for research papers in **Integrated Circuit Design, Solid-State Circuits, and VLSI Systems** (targeted at IEEE ISSCC, IEEE JSSC, IEEE VLSI Symposium, ACM/IEEE DAC, DATE, ICCAD, IEEE CICC, IEEE TCAS-I/II).

---

## 1. Hardware Metrics and Figure of Merit (FoM) Standards

IC design papers require precise quantification of Power, Performance, Area (PPA), and industry-standard Figures of Merit:
- **Process Technology**: Node naming with foundry classification (e.g., TSMC 28-nm High-Performance Mobile (HPM) CMOS, Intel 16 FinFET, SkyWater 130-nm, IHP 130-nm BiCMOS).
- **Core / Die Area**: State both active core area and total chip area including IO pads ($\text{mm}^2$ or $\mu\text{m}^2$).
- **Supply Voltage ($V_{DD}$)**: Nominal voltage and voltage scaling range (e.g., $0.6\,\text{V} - 1.1\,\text{V}$).
- **Operating Frequency ($f_{\mathrm{clk}}$)**: Maximum clock frequency in MHz or GHz under worst-case PVT (process, voltage, temperature) corners.
- **Power Consumption**: Breakdown of total power into dynamic switching power and leakage power (mW, $\mu\text{W}$, or nW).
- **Energy Efficiency**: Application-specific normalized metric:
  - Digital / AI Accelerators: $\text{TOPS/W}$ (Tera-Operations Per Second per Watt), $\text{pJ/MAC}$, or $\text{fJ/cycle}$.
  - Transceivers / SerDes: $\text{pJ/bit}$ or $\text{mW/Gbps}$.
  - ADCs: Walden FoM ($\mathrm{FoM}_W = \frac{P}{2^{\mathrm{ENOB}} \cdot f_s}$) in $\text{fJ/conv-step}$, Schreier FoM ($\mathrm{FoM}_S = \mathrm{SNDR} + 10 \log_{10}(B / P)$) in $\text{dB}$.
  - RF / LNA: Noise Figure ($\text{NF}$ in dB), IIP3 ($\text{dBm}$), $S_{11}$ ($\text{dB}$).

---

## 2. Standard Section Blueprints for IC Design

### Section I: Introduction
1. **Application Context & Driver**: Emerging high-demand application (e.g., on-device LLM inference, 6G sub-THz beamforming front-end, ultra-low-power biomedical sensor, high-speed optical interconnect).
2. **Hardware Bottleneck**: Inability of conventional circuit topologies to meet energy/area constraints (e.g., memory wall in Von-Neumann architectures, clock skew in high-frequency domains, 1/f noise and linearity trade-offs in sub-micron CMOS).
3. **Shortcomings of Prior Art**: Direct comparison with state-of-the-art silicon implementations.
4. **Key Contributions (Bulleted)**:
   - *Circuit Innovation 1*: Novel topology (e.g., asynchronous charge-recovery logic, dual-edge clock distribution, adaptive voltage scaling).
   - *Architecture Innovation 2*: Pipelined compute datapath or sparsity-aware processing element array.
   - *Silicon / Experimental Demonstration*: Fabricated test chip in $XX$-nm CMOS, achieving $YY\,\text{TOPS/W}$ at $ZZ\,\text{mW}$.
5. **Paper Organization**: Brief roadmap of the paper.

---

### Section II: Proposed Architecture and Circuit Topologies
1. **Top-Level System Block Diagram**:
   - High-level overview: Global controller, memory hierarchy (SRAM/eDRAM), datapath / systolic array, clock and power management unit.
2. **Detailed Circuit-Level Implementation**:
   - Transistor-level schematic of critical sub-circuits (e.g., processing element PE, sense amplifier, charge pump, level shifter, driver).
   - Detailed timing diagram showing clock phases, control triggers, and critical delay paths.
   - Sizing and design considerations for mitigating parasitics, leakage, and mismatch.
3. **Calibration & Robustness Techniques**:
   - Techniques for PVT corner tolerance, offset cancellation, or digital-assisted error correction.

---

### Section III: Physical Design & Implementation Details
1. **EDA Methodology & Flow**:
   - Synthesis tool (Synopsys Design Compiler / Cadence Genus), P&R (Innovus / ICC2 / OpenROAD).
   - Sign-off timing and extraction (PrimeTime, StarRC, Calibre DRC/LVS).
2. **Floorplan & Layout Considerations**:
   - Symmetric placement for differential pairs, power grid IR-drop suppression, guard rings for substrate noise isolation, clock tree synthesis (CTS) topology.

---

### Section IV: Measurement Results and Silicon Verification
1. **Measurement Setup**:
   - Testboard design (PCB), probe station, high-speed oscilloscope, logic analyzer, BERT (Bit Error Rate Tester), or spectrum analyzer.
2. **Key Silicon Characterization Visuals**:
   - **Chip Micrograph (Die Photo)**: High-resolution annotated image highlighting core blocks, pad ring, and scale bar.
   - **Shmoo Plot**: Operating voltage ($V_{DD}$) vs maximum frequency ($f_{\max}$) demonstrating functional margins.
   - **Power Breakdown Chart**: Pie chart or stacked bar chart illustrating power consumed by MAC array, clock network, SRAM, and control logic.
   - **Waveforms / Eye Diagrams**: Measured transient waveforms, eye height/width, or spectrum plots.
3. **Trade-off and Sensitivity Curves**:
   - Efficiency vs Frequency, Power vs Supply Voltage, Error-rate vs Voltage scaling.

---

### Section V: State-of-the-Art Comparison Table (Mandatory in ISSCC/JSSC/DAC)
Every IC paper MUST feature a comprehensive comparison table following strict `booktabs` format:

```latex
\begin{table*}[t]
\centering
\caption{Comparison with State-of-the-Art Accelerators / Implementations}
\label{tab:sota_comparison}
\begin{tabular}{lccccc}
\toprule
\textbf{Metric} & \textbf{[Ref 1]} & \textbf{[Ref 2]} & \textbf{[Ref 3]} & \textbf{[Ref 4]} & \textbf{This Work} \\
\midrule
Conference / Journal & ISSCC 2023 & JSSC 2024 & VLSI 2023 & DAC 2024 & -- \\
Technology [nm] & 40 & 28 & 16 & 28 & \textbf{28} \\
Supply Voltage [V] & 0.9 & 0.8 & 0.75 & 0.9 & \textbf{0.6--0.9} \\
Core Area [$\text{mm}^2$] $\downarrow$ & 1.25 & 0.84 & 0.52 & 0.71 & \textbf{0.42} \\
Max Frequency [GHz] $\uparrow$ & 0.8 & 1.0 & 1.4 & 1.1 & \textbf{1.2} \\
Total Power [mW] $\downarrow$ & 120 & 85 & 55 & 78 & \textbf{45} \\
Precision & INT8 & INT8 & INT8/FP16 & INT8 & \textbf{INT8/INT4} \\
Peak Throughput [TOPS] $\uparrow$ & 1.64 & 2.05 & 3.58 & 2.25 & \textbf{2.46} \\
Energy Efficiency [TOPS/W] $\uparrow$ & 13.7 & 24.1 & 65.1 & 28.8 & \textbf{54.7} \\
\bottomrule
\end{tabular}
\end{table*}
```

---

### Section VI: Conclusion
- Summary of the proposed circuit/architecture.
- Restatement of key silicon-proven metrics (PPA, FoM, area reduction).
- Significance for next-generation computing or communication systems.
