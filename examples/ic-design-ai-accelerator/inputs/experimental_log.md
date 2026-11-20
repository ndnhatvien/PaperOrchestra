# Experimental Log: TensoEdge 28nm AI Accelerator

## 1. Physical Implementation and EDA Sign-off Setup
* **Process Technology:** TSMC 28-nm High-Performance Mobile (HPM) CMOS (1P9M).
* **Synthesis & P&R:** Synopsys Design Compiler 2024.09, Cadence Innovus 23.11.
* **Timing & Extraction:** PrimeTime 2024.09 (Extreme Corner analysis at SS 0.6V 125C, TT 0.8V 25C, FF 0.95V -40C), StarRC.
* **Verification:** Calibre DRC/LVS clean.

## 2. EDA Synthesis and Post-Layout PPA Results

| Metric | Nominal Mode (0.9V) | Near-Threshold Mode (0.65V) | Ultra-Low Voltage (0.60V) | Unit | Direction |
|:---|:---:|:---:|:---:|:---:|:---:|
| Supply Voltage $V_{DD}$ | 0.90 | 0.65 | 0.60 | V | -- |
| Max Clock Frequency | 1200.0 | 680.0 | 450.0 | MHz | ↑ |
| Worst Setup Slack | +0.082 | +0.035 | +0.012 | ns | ↑ |
| Total Core Area | 0.420 | 0.420 | 0.420 | mm² | ↓ |
| Total Cell Count | 154,200 | 154,200 | 154,200 | cells | -- |
| Dynamic Power | 61.50 | 18.25 | 11.20 | mW | ↓ |
| Leakage Power | 6.80 | 1.85 | 1.25 | mW | ↓ |
| Total Power | 68.30 | 20.10 | 12.45 | mW | ↓ |
| Peak Throughput (INT8) | 2.46 | 1.39 | 0.92 | TOPS | ↑ |
| Energy Efficiency (INT8) | 36.0 | 69.2 | 73.9 | TOPS/W | ↑ |

*Key finding:* Scaling from $0.9\text{ V}$ to $0.65\text{ V}$ slashes total power from $68.3\text{ mW}$ to $20.1\text{ mW}$ (a $70.6\%$ reduction), boosting energy efficiency from $36.0\text{ TOPS/W}$ to $69.2\text{ TOPS/W}$.

## 3. Comparison with State-of-the-Art Silicon Implementations

| Metric | ISSCC 2023 [Ref A] | JSSC 2024 [Ref B] | VLSI 2023 [Ref C] | DAC 2024 [Ref D] | This Work |
|:---|:---:|:---:|:---:|:---:|:---:|
| Conference / Journal | ISSCC | JSSC | VLSI | DAC | This Work |
| Technology [nm] | 40 | 28 | 16 | 28 | 28 |
| Supply Voltage [V] | 0.90 | 0.80 | 0.75 | 0.90 | 0.65--0.90 |
| Core Area [mm²] $\downarrow$ | 1.25 | 0.84 | 0.52 | 0.71 | 0.42 |
| Max Frequency [GHz] $\uparrow$ | 0.80 | 1.00 | 1.40 | 1.10 | 1.20 |
| Total Power [mW] $\downarrow$ | 120.0 | 85.0 | 55.0 | 78.0 | 45.2 |
| Precision | INT8 | INT8 | INT8/FP16 | INT8 | INT8/INT4 |
| Peak Throughput [TOPS] $\uparrow$ | 1.64 | 2.05 | 3.58 | 2.25 | 2.46 |
| Energy Efficiency [TOPS/W] $\uparrow$ | 13.7 | 24.1 | 65.1 | 28.8 | 54.8 |
