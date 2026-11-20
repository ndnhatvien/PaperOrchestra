# Experimental Log: RIS-Assisted Sub-THz 6G Beamforming

## 1. Simulation Setup and Parameters
* **Carrier Frequency:** $f_c = 140$ GHz (D-band sub-THz).
* **System Bandwidth:** $B = 2.0$ GHz.
* **Transmitter:** Base Station with $M = 64$ antennas (Uniform Planar Array).
* **RIS Array Size:** $N = 256$ reflecting meta-elements ($16 \times 16$).
* **Users:** $K = 8$ single-antenna users uniformly distributed in a $100\text{ m} \times 100\text{ m}$ cell.
* **Thermal Noise:** $-174$ dBm/Hz with $7$ dB receiver noise figure (Total noise power $\sigma_k^2 = -74$ dBm).
* **Channel Realizations:** 1,000 independent Monte Carlo channel drops.

## 2. Spectral Efficiency vs. Transmit Power
Comparison of achievable sum-rate (bps/Hz) under varying transmit power $P_{\max}$ (dBm):

| Transmit Power $P_{\max}$ [dBm] | Random Phase [bps/Hz] | SDR Baseline [bps/Hz] | Manifold Optimization [bps/Hz] | Proposed 2-bit FP-ADMM [bps/Hz] | Upper Bound (Continuous) [bps/Hz] |
|:---:|:---:|:---:|:---:|:---:|:---:|
| 10 | 4.82 | 8.15 | 8.95 | 9.42 | 9.85 |
| 15 | 7.35 | 12.60 | 13.80 | 14.75 | 15.30 |
| 20 | 10.12 | 17.45 | 18.90 | 20.35 | 21.10 |
| 25 | 13.05 | 22.30 | 24.15 | 26.10 | 27.05 |
| 30 | 15.90 | 27.10 | 29.40 | 31.85 | 32.90 |

*Key finding:* The proposed 2-bit FP-ADMM achieves $31.85$ bps/Hz at $30$ dBm, which is $96.8\%$ of the continuous-phase upper bound ($32.90$ bps/Hz) and outperforms conventional SDR ($27.10$ bps/Hz) by $17.5\%$.

## 3. Computational Complexity and Execution Runtime
Average runtime per channel realization in milliseconds (Intel Xeon 3.2 GHz, MATLAB 2026a):

| Array Size $N$ | SDR Baseline [ms] $\downarrow$ | Manifold Opt [ms] $\downarrow$ | Proposed FP-ADMM [ms] $\downarrow$ | Speedup vs SDR [$\times$] $\uparrow$ |
|:---:|:---:|:---:|:---:|:---:|
| 64 | 485.2 | 124.5 | 28.4 | 17.1 |
| 128 | 1820.0 | 380.2 | 52.1 | 34.9 |
| 256 | 6450.0 | 1140.0 | 98.6 | 65.4 |
| 512 | 28400.0 | 3920.0 | 195.4 | 145.3 |

## 4. Energy Efficiency Performance
Overall system energy efficiency (Mbits/Joule) accounting for static power dissipation:
- Unassisted Baseline: $4.12$ Mbits/J
- SDR Continuous: $6.85$ Mbits/J
- Proposed 2-bit FP-ADMM: $9.74$ Mbits/J ($2.36\times$ over unassisted)
