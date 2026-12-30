import os
import re
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np

# Publication-grade IEEE formatting
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.size"] = 10
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["axes.titlesize"] = 11.5
plt.rcParams["xtick.labelsize"] = 9
plt.rcParams["ytick.labelsize"] = 9
plt.rcParams["legend.fontsize"] = 9
plt.rcParams["figure.dpi"] = 300

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BENCH_DIR = os.path.join(ROOT_DIR, "benchmark_results")
OUTPUT_DIRS = [
    os.path.join(ROOT_DIR, "figures"),
    os.path.join(ROOT_DIR, "latex", "figures"),
]
for d in OUTPUT_DIRS:
    os.makedirs(d, exist_ok=True)


def save_fig(fig, name: str):
    for d in OUTPUT_DIRS:
        path = os.path.join(d, name)
        fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved {name}")


def read_text_auto(path: str) -> str:
    """Read UTF-8 or UTF-16 (PowerShell-redirected) text files cleanly."""
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8", errors="ignore")


def parse_benchmark_file(path: str) -> dict:
    """Parse Mean, Std, Min, Max directly from raw_benchmark_runner.py output."""
    data = {}
    pattern = re.compile(
        r"^(?P<label>.+?):\s+Mean\s*=\s*(?P<mean>[0-9.]+)\s*ms,\s*Std\s*=\s*(?P<std>[0-9.]+)\s*ms,\s*Min\s*=\s*(?P<min>[0-9.]+)\s*ms,\s*Max\s*=\s*(?P<max>[0-9.]+)\s*ms"
    )
    for line in read_text_auto(path).splitlines():
        m = pattern.match(line.strip())
        if m:
            data[m.group("label").strip()] = {
                "mean": float(m.group("mean")),
                "std": float(m.group("std")),
                "min": float(m.group("min")),
                "max": float(m.group("max")),
            }
    return data


def parse_gas_file(path: str) -> tuple[list, list]:
    """Parse method and deployment gas averages directly from raw_gas_reporter.txt."""
    methods = []
    deployments = []
    section = None
    for line in read_text_auto(path).splitlines():
            if "Methods" in line:
                section = "methods"
                continue
            elif "Deployments" in line:
                section = "deployments"
                continue
            if "│" in line or "|" in line:
                parts = [p.strip() for p in re.split(r"[│|·]", line) if p.strip()]
                if section == "methods" and len(parts) >= 6:
                    contract, method = parts[0], parts[1]
                    if contract in ("ClientGateway", "JobOrchestrator") and parts[-3].isdigit():
                        avg_gas = int(parts[-3])
                        methods.append((f"{contract}.{method}", avg_gas))
                elif section == "deployments" and len(parts) >= 3:
                    contract = parts[0]
                    if contract in ("ClientGateway", "Groth16Verifier", "JobOrchestrator"):
                        nums = [int(x) for x in parts if x.isdigit()]
                        if nums:
                            deployments.append((contract, nums[0]))
    return methods, deployments


aws_bench = parse_benchmark_file(os.path.join(BENCH_DIR, "aws_benchmark_output.txt"))
local_bench = parse_benchmark_file(os.path.join(BENCH_DIR, "raw_benchmark_output.txt"))
gas_methods, gas_deployments = parse_gas_file(os.path.join(BENCH_DIR, "raw_gas_reporter.txt"))

assert len(aws_bench) == 11, f"Expected 11 AWS primitives, got {len(aws_bench)}"
assert len(local_bench) == 11, f"Expected 11 local primitives, got {len(local_bench)}"
assert len(gas_methods) == 11, f"Expected 11 gas methods, got {len(gas_methods)}"
assert len(gas_deployments) == 3, f"Expected 3 gas deployments, got {len(gas_deployments)}"


# ==============================================================================
# INFOGRAPHIC A: End-to-End PQC-ZTDCA Architecture & Protocol Workflow
# ==============================================================================
def draw_box(ax, x, y, w, h, title, body, fc, ec, title_color="#0f172a", header_h=0.052, body_fs=7.6):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.008,rounding_size=0.018",
        facecolor=fc, edgecolor=ec, linewidth=1.6
    )
    ax.add_patch(box)
    # Separator line under header
    sep_y = y + h - header_h
    ax.plot([x + 0.008, x + w - 0.008], [sep_y, sep_y], color=ec, linewidth=0.9, alpha=0.55)
    ax.text(x + w / 2, y + h - header_h / 2, title, ha="center", va="center",
            fontsize=8.8, fontweight="bold", color=title_color)
    ax.text(x + w / 2, y + (h - header_h) / 2, body, ha="center", va="center",
            fontsize=body_fs, color="#1f2937", linespacing=1.35)


def draw_arrow(ax, x1, y1, x2, y2, label="", rad=0.0, color="#374151", text_offset=(0, 0.02)):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55",
                        color=color, lw=1.6, connectionstyle=f"arc3,rad={rad}")
    )
    if label:
        mx, my = (x1 + x2) / 2 + text_offset[0], (y1 + y2) / 2 + text_offset[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=7.4,
                fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))


fig, ax = plt.subplots(figsize=(12.8, 6.4))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

ax.text(0.5, 0.975, "PQC-ZTDCA End-to-End Architecture & Verified Execution Pipeline",
        ha="center", va="top", fontsize=13.5, fontweight="bold", color="#0f172a")
ax.text(0.5, 0.935, "AWS c6a.xlarge (AMD EPYC 7R13, SEV-SNP Enabled) + Ethereum EVM (Solidity 0.8.24 / BN128 Groth16)",
        ha="center", va="top", fontsize=9.2, color="#475569")

# Top row: Client -> Chain A -> Relayer -> Chain B
draw_box(ax, 0.02, 0.59, 0.215, 0.28,
         "1. Client SDK",
         "• TenSEAL CKKS Enc (4.82 ms)\n"
         "• AES-GCM + ML-DSA-65 Sign\n"
         "  (3,309 B sig, 0.78 ms)\n"
         "• Hybrid Encaps (0.16 ms)\n"
         "  ML-KEM-768 + X25519",
         fc="#eff6ff", ec="#2563eb")

draw_box(ax, 0.278, 0.59, 0.20, 0.28,
         "2. ClientGateway (Chain A)",
         "• registerAndFundJob()\n"
         "  71,881 avg gas\n"
         "• Escrows Client Budget\n"
         "• releasePayment()\n"
         "  36,383 avg gas",
         fc="#f0fdf4", ec="#16a34a")

draw_box(ax, 0.522, 0.59, 0.19, 0.28,
         "3. Cross-Chain Relayer",
         "• Watches Funded &\n"
         "  Completed Events\n"
         "• Bridges Job Metadata\n"
         "• Triggers Settlement\n"
         "  Upon ZK Proof",
         fc="#fefce8", ec="#ca8a04")

draw_box(ax, 0.755, 0.59, 0.225, 0.28,
         "4. JobOrchestrator (Chain B)",
         "• receiveCrossChainJob (192.5k)\n"
         "• submitBid + Quote (142.9k)\n"
         "• assignWinner (EffectiveStake)\n"
         "• submitProof (284,914 gas)\n"
         "  via Groth16Verifier.sol",
         fc="#faf5ff", ec="#7c3aed")

# Bottom row: IPFS + Confidential Worker TEE + ZK Prover
draw_box(ax, 0.02, 0.08, 0.26, 0.34,
         "5. Content-Addressed Storage",
         "• Encrypted Payload Manifest\n"
         "• Nonce + AES-GCM Ciphertext\n"
         "• Client ML-DSA-65 Public Key\n"
         "  & Detached Signature\n"
         "• Content CID Referenced On-Chain",
         fc="#f8fafc", ec="#64748b")

draw_box(ax, 0.345, 0.06, 0.635, 0.38,
         "6. Confidential Worker Enclave (AWS c6a.xlarge • AMD SEV-SNP • STRICT_TEE=true)",
         "• Hardware Device: /dev/sev-guest (crw-rw-rw- 10,263) at VMPL0  |  Encrypted Guest RAM\n"
         "• Identity Binding: report_data = SHA-256(ML-KEM-768 PK || X25519 PK) [1,184 B + 32 B]\n"
         "• AMD Root of Trust: ARK (self-signed) -> ASVK -> VLEK signed 1,184 B Report (TCB: 4/0/31/225)\n"
         "• Compute & Verify: ML-DSA Verify (0.21 ms) -> Decaps (0.14 ms) -> Eval (4.23 ms CKKS / y=x²+10)\n"
         "• ZK Prover (ComputeRelation): c_x = Poseidon(x, r), c_y = Poseidon(y) -> Groth16 (1067.96 ms)",
         fc="#fff1f2", ec="#e11d48", title_color="#9f1239", header_h=0.055, body_fs=7.4)

draw_arrow(ax, 0.235, 0.73, 0.278, 0.73, "Fund\nETH", text_offset=(0, 0.05))
draw_arrow(ax, 0.478, 0.73, 0.522, 0.73, "Event", text_offset=(0, 0.045))
draw_arrow(ax, 0.712, 0.73, 0.755, 0.73, "Bridge", text_offset=(0, 0.045))
draw_arrow(ax, 0.13, 0.59, 0.14, 0.42, "Upload\nManifest", text_offset=(-0.055, 0))
draw_arrow(ax, 0.28, 0.25, 0.345, 0.25, "Fetch CID\n+ Sig", text_offset=(0, 0.052))
draw_arrow(ax, 0.89, 0.59, 0.865, 0.44, "Enc Key +\nWinner", text_offset=(0.06, 0), color="#7c3aed")
draw_arrow(ax, 0.77, 0.44, 0.795, 0.59, "Bid + Report /\nGroth16 Proof", text_offset=(-0.08, 0), color="#e11d48")

save_fig(fig, "fig_arch_infographic.png")


# ==============================================================================
# INFOGRAPHIC B: Dual-Layer Verifiable Trust (AMD SEV-SNP + Groth16 Circuit)
# ==============================================================================
fig, ax = plt.subplots(figsize=(12.6, 5.6))
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

ax.text(0.5, 0.968, "Dual-Layer Verifiable Trust: Hardware Root-of-Trust & Groth16 ZK-SNARK Pipeline",
        ha="center", va="top", fontsize=13, fontweight="bold", color="#0f172a")

# Left Panel: AMD SEV-SNP Attestation
left_panel = FancyBboxPatch((0.02, 0.04), 0.465, 0.86, boxstyle="round,pad=0.01,rounding_size=0.02",
                            facecolor="#f8fafc", edgecolor="#0f766e", linewidth=1.6)
ax.add_patch(left_panel)
ax.text(0.2525, 0.885, "Layer 1: Hardware Attestation (AMD SEV-SNP)", ha="center", va="top",
        fontsize=10.5, fontweight="bold", color="#0f766e")

draw_box(ax, 0.04, 0.635, 0.425, 0.20,
         "AMD Root-of-Trust Certificate Chain",
         "ARK (Self-Signed) -> ASVK (Signed by ARK) -> VLEK (Signed by ASVK)\n"
         "Verified via snpguest verify certs (TCB: BL=4, TEE=0, SNP=31, uCode=225)",
         fc="#ecfeff", ec="#0891b2", header_h=0.052, body_fs=7.5)

draw_box(ax, 0.04, 0.355, 0.425, 0.21,
         "Ephemeral PQC Identity Bound in PSP Report",
         "ML-KEM-768 PK (1,184 B) || X25519 PK (32 B)\n"
         "report_data = SHA-256(PKs): 9eb3585e4913226a...3acc72d5\n"
         "SHA-384 Measurement: 1d8ee9bae96e2b88...46c1bf5b",
         fc="#f0fdfa", ec="#0d9488", header_h=0.052, body_fs=7.5)

draw_box(ax, 0.04, 0.075, 0.425, 0.21,
         "1,184-Byte Version 5 Report (report.bin)",
         "Generated at VMPL0 via /dev/sev-guest (STRICT_TEE=true)\n"
         "Guest Policy: 0x2030000 (Debug Allowed: false)\n"
         "snpguest verify attestation: VEK signed the Attestation Report!",
         fc="#ccfbf1", ec="#0f766e", header_h=0.052, body_fs=7.5)

draw_arrow(ax, 0.2525, 0.635, 0.2525, 0.565, color="#0f766e")
draw_arrow(ax, 0.2525, 0.355, 0.2525, 0.285, color="#0f766e")

# Right Panel: Groth16 ZK-SNARK
right_panel = FancyBboxPatch((0.515, 0.04), 0.465, 0.86, boxstyle="round,pad=0.01,rounding_size=0.02",
                             facecolor="#f8fafc", edgecolor="#4338ca", linewidth=1.6)
ax.add_patch(right_panel)
ax.text(0.7475, 0.885, "Layer 2: Verifiable Compute (Groth16 / BN128)", ha="center", va="top",
        fontsize=10.5, fontweight="bold", color="#4338ca")

draw_box(ax, 0.535, 0.635, 0.425, 0.20,
         "Private Enclave Witness Inputs",
         "Private Input x (e.g., x = 5)  |  Blinding Randomness r\n"
         "Circuit: compute_relation.circom (Circom 2.1.9)",
         fc="#eef2ff", ec="#6366f1", header_h=0.052, body_fs=7.5)

draw_box(ax, 0.535, 0.355, 0.425, 0.21,
         "R1CS Poseidon Commitments & Arithmetic",
         "1) Input Commitment: c_x = Poseidon(x, r)\n"
         "2) Integer Relation: y = x² + 10  (x_sq <== x * x)\n"
         "3) Output Digest: c_y = Poseidon(y) | Prove: 1067.96 ms",
         fc="#e0e7ff", ec="#4f46e5", header_h=0.052, body_fs=7.5)

draw_box(ax, 0.535, 0.075, 0.425, 0.21,
         "On-Chain Settlement (Groth16Verifier.sol)",
         "BN128 Pairing Check over Public Signals [c_x, c_y]\n"
         "Valid Proof: Pass (284,914 gas) -> Reward (+10 Rep)\n"
         "Tampered Proof / Digest: Reverts (Invalid Groth16 ZK-SNARK Proof)",
         fc="#ede9fe", ec="#6d28d9", header_h=0.052, body_fs=7.5)

draw_arrow(ax, 0.7475, 0.635, 0.7475, 0.565, color="#4338ca")
draw_arrow(ax, 0.7475, 0.355, 0.7475, 0.285, color="#4338ca")

save_fig(fig, "fig_tee_zk_infographic.png")


# ==============================================================================
# FIGURE 1: Cryptographic & Attestation Artifact Sizes (Log Scale)
# ==============================================================================
fig, ax = plt.subplots(figsize=(10.6, 4.8))
schemes = [
    "X25519\n(RFC 7748)",
    "ECDSA\n(secp256k1)",
    "RSA-2048\n(Legacy)",
    "ML-KEM-768\n(FIPS 203)",
    "Hybrid KEM\n(ML-KEM+X25519)",
    "ML-DSA-65\n(FIPS 204)",
    "AMD SEV-SNP\nReport (V5)"
]
pk_or_identity = [32, 64, 256, 1184, 1216, 1952, 64]
ct_sig_or_report = [32, 64, 256, 1088, 1120, 3309, 1184]

x = np.arange(len(schemes))
width = 0.38

rects1 = ax.bar(x - width/2, pk_or_identity, width,
                label="Public Key / Report Data Binding (Bytes)",
                color="#2563eb", edgecolor="#0f172a", linewidth=0.8)
rects2 = ax.bar(x + width/2, ct_sig_or_report, width,
                label="Ciphertext / Signature / Attestation Report (Bytes)",
                color="#ea580c", edgecolor="#0f172a", linewidth=0.8)

ax.set_ylabel("Size in Bytes (Log Scale)")
ax.set_title("Cryptographic & Hardware Attestation Artifact Sizes")
ax.set_xticks(x)
ax.set_xticklabels(schemes)
ax.set_yscale("log")
ax.set_ylim(15, 9500)
ax.legend(loc="upper left", frameon=True)
ax.grid(axis="y", linestyle="--", alpha=0.45)

for rect in list(rects1) + list(rects2):
    h = rect.get_height()
    ax.annotate(f"{h:,}B", xy=(rect.get_x() + rect.get_width()/2, h),
                xytext=(0, 4), textcoords="offset points",
                ha="center", va="bottom", fontsize=7.2, fontweight="bold")

save_fig(fig, "fig1_cryptographic_sizes.png")


# ==============================================================================
# FIGURE 3: Empirical Cloud (AWS EPYC 7R13 SEV-SNP) vs Local (Intel i5-13420H)
# ==============================================================================
ordered_keys = [
    ("Hybrid Keygen (ML-KEM-768 + X25519)", "Hybrid Keygen\n(ML-KEM+X25519)"),
    ("Hybrid Encapsulation (Client)", "Hybrid Encaps\n(Client)"),
    ("Hybrid Decapsulation (Worker)", "Hybrid Decaps\n(Worker)"),
    ("ML-DSA-65 Keygen (FIPS 204)", "ML-DSA-65\nKeygen"),
    ("ML-DSA-65 Sign (FIPS 204)", "ML-DSA-65\nSign"),
    ("ML-DSA-65 Verify (FIPS 204)", "ML-DSA-65\nVerify"),
    ("TenSEAL CKKS Decrypt", "TenSEAL CKKS\nDecrypt"),
    ("TenSEAL CKKS Homomorphic Eval", "TenSEAL CKKS\nEval (x²+10)"),
    ("TenSEAL CKKS Encrypt (4 slots)", "TenSEAL CKKS\nEncrypt (4 slots)"),
    ("Groth16 Local Verifier", "Groth16 CLI\nVerify"),
    ("Groth16 Prover (ComputeRelation)", "Groth16 Prover\n(ComputeRelation)"),
]

labels = [lbl for _, lbl in ordered_keys]
aws_means = [aws_bench[k]["mean"] for k, _ in ordered_keys]
aws_stds = [aws_bench[k]["std"] for k, _ in ordered_keys]
loc_means = [local_bench[k]["mean"] for k, _ in ordered_keys]
loc_stds = [local_bench[k]["std"] for k, _ in ordered_keys]

fig, ax = plt.subplots(figsize=(10.5, 6.2))
y = np.arange(len(labels))
h = 0.36

b1 = ax.barh(y + h/2, loc_means, height=h, xerr=loc_stds, capsize=3,
             label="Local Baseline: Windows 10, Intel Core i5-13420H (No TEE)",
             color="#94a3b8", edgecolor="#1e293b", linewidth=0.8, error_kw=dict(lw=0.9))
b2 = ax.barh(y - h/2, aws_means, height=h, xerr=aws_stds, capsize=3,
             label="AWS c6a.xlarge: Ubuntu 24.04, AMD EPYC 7R13 (SEV-SNP Enabled)",
             color="#0f766e", edgecolor="#0f172a", linewidth=0.8, error_kw=dict(lw=0.9))

ax.set_yticks(y)
ax.set_yticklabels(labels)
ax.set_xscale("log")
ax.set_xlim(0.03, 32000)
ax.set_xlabel("Execution Latency (Milliseconds, Log Scale, Mean ± Std; N=50 PQC/CKKS, N=15 Groth16)")
ax.set_title("Measured Latency Breakdown: AWS AMD SEV-SNP Enclave vs. Local Host")
ax.legend(loc="lower right", frameon=True)
ax.grid(axis="x", linestyle="--", alpha=0.5)

for bar, std in zip(b2, aws_stds):
    w = bar.get_width()
    pos = max(w + std, w * 1.12)
    txt = f"{w:.2f} ms" if w >= 10 else f"{w:.3f} ms"
    ax.text(pos * 1.08, bar.get_y() + bar.get_height()/2, txt,
            va="center", ha="left", fontsize=7.5, fontweight="bold", color="#0f766e")

for bar, std in zip(b1, loc_stds):
    w = bar.get_width()
    pos = max(w + std, w * 1.12)
    txt = f"{w:.2f} ms" if w >= 10 else f"{w:.3f} ms"
    ax.text(pos * 1.08, bar.get_y() + bar.get_height()/2, txt,
            va="center", ha="left", fontsize=7.5, color="#475569")

save_fig(fig, "fig_cloud_vs_local_latency.png")


# ==============================================================================
# FIGURE 4: Real EVM Gas Profile (hardhat-gas-reporter, Production Groth16)
# ==============================================================================
gas_sorted = sorted(gas_methods, key=lambda item: item[1])
m_names = [m[0] for m in gas_sorted]
m_vals = [m[1] for m in gas_sorted]
m_colors = ["#dc2626" if "submitProof" in n else ("#2563eb" if "ClientGateway" in n else "#4f46e5") for n in m_names]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"width_ratios": [1.8, 1.0]})

bars1 = ax1.barh(m_names, m_vals, color=m_colors, edgecolor="#0f172a", linewidth=0.8, height=0.62)
ax1.set_xlabel("Average Gas Units (Solc 0.8.24, paris EVM)")
ax1.set_title("(a) Smart Contract Transaction Gas")
ax1.set_xlim(0, 345000)
ax1.grid(axis="x", linestyle="--", alpha=0.45)

for bar in bars1:
    w = bar.get_width()
    ax1.text(w + 5000, bar.get_y() + bar.get_height()/2, f"{int(w):,}",
             va="center", ha="left", fontsize=8, fontweight="bold")

legend_handles = [
    mpatches.Patch(color="#dc2626", label="Groth16 Pairing Verification"),
    mpatches.Patch(color="#4f46e5", label="JobOrchestrator State Ops"),
    mpatches.Patch(color="#2563eb", label="ClientGateway Escrow Ops"),
]
ax1.legend(handles=legend_handles, loc="lower right", fontsize=8, frameon=True)

dep_sorted = sorted(gas_deployments, key=lambda item: item[1])
d_names = [d[0] for d in dep_sorted]
d_vals = [d[1] for d in dep_sorted]
d_pcts = [v / 60000000 * 100 for v in d_vals]

bars2 = ax2.bar(d_names, d_vals, color=["#dc2626", "#2563eb", "#4f46e5"],
                edgecolor="#0f172a", linewidth=0.8, width=0.52)
ax2.set_ylabel("Deployment Gas Units")
ax2.set_title("(b) One-Time Contract Deployments")
ax2.set_ylim(0, 4800000)
ax2.grid(axis="y", linestyle="--", alpha=0.45)
ax2.tick_params(axis="x", rotation=12)

for bar, pct in zip(bars2, d_pcts):
    h_val = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width()/2, h_val + 90000,
             f"{int(h_val):,}\n({pct:.1f}% blk)", ha="center", va="bottom",
             fontsize=7.8, fontweight="bold")

fig.suptitle("Measured On-Chain Gas Consumption with Production SnarkJS Groth16Verifier",
             fontsize=12, fontweight="bold", y=1.02)
plt.tight_layout()
save_fig(fig, "fig_verified_gas_profile.png")


# ==============================================================================
# FIGURE 5: Reputation & Slashing Dynamics (JobOrchestrator.sol Parameters)
# ==============================================================================
fig, ax = plt.subplots(figsize=(8.8, 4.4))
jobs = np.arange(0, 11)
# Honest worker: +10 reputationReward per valid Groth16 submission
honest_rep = jobs * 10

# Adversarial worker: builds rep on jobs 1-2, breaches SLA on job 3 (-30 floored at 0),
# recovers on 4-6, breaches again on job 7 (-30)
adv_rep = [0, 10, 20, 0, 10, 20, 30, 0, 10, 20, 30]

ax.plot(jobs, honest_rep, marker="o", linewidth=2.2, color="#16a34a",
        label="Honest Worker (+10 reputationReward per verified Groth16 proof)")
ax.plot(jobs, adv_rep, marker="s", linewidth=2.2, linestyle="--", color="#dc2626",
        label="Defaulting Worker (-30 reputationPenalty on 5-min failover + 100% slash)")

ax.annotate("SLA Timeout (Job 3)\n100% Stake Slashed\nRep Floored to 0",
            xy=(3, 0), xytext=(2.45, 58),
            arrowprops=dict(facecolor="#dc2626", arrowstyle="->", lw=1.3),
            fontsize=8.2, fontweight="bold", color="#991b1b",
            bbox=dict(boxstyle="round,pad=0.3", fc="#fef2f2", ec="#dc2626"))

ax.annotate("2nd SLA Breach (Job 7)\n-30 Rep Penalty",
            xy=(7, 0), xytext=(7.1, 45),
            arrowprops=dict(facecolor="#dc2626", arrowstyle="->", lw=1.3),
            fontsize=8.2, fontweight="bold", color="#991b1b",
            bbox=dict(boxstyle="round,pad=0.3", fc="#fef2f2", ec="#dc2626"))

ax.set_xlabel("Sequential Job Auctions")
ax.set_ylabel("On-Chain Reputation Score (workerReputation)")
ax.set_title("Reputation & Failover Slashing Dynamics (JobOrchestrator.sol)")
ax.set_xticks(jobs)
ax.set_ylim(-5, 112)
ax.grid(True, linestyle="--", alpha=0.45)
ax.legend(loc="upper left", frameon=True)

save_fig(fig, "fig5_reputation_slashing_dynamics.png")
print("All verified research figures generated successfully.")
