# Calculates the shannon entropy from the resulting bits file

import math
import sys
from collections import Counter

def analyze_entropy(file_path):
    try:
        with open(file_path, 'r') as f:
            raw_data = f.read().replace('\n', '').replace('\r', '').strip()
            
        bits = [c for c in raw_data if c in ('0', '1')]
        total_bits = len(bits)

        if total_bits == 0:
            print("Error: No bits found in file.")
            return

        # 1. Calculate Probabilities
        counts = Counter(bits)
        p0 = counts['0'] / total_bits
        p1 = counts['1'] / total_bits

        print(f"--- Analysis of {file_path} ---")
        print(f"Total Bits processed: {total_bits}")
        print(f"Bias Breakdown: Zero={p0:.4f}, One={p1:.4f}")


        # 2. Calculate Min-Entropy (Worst Case - NIST Standard)
        # H_min = -log2(max(p0, p1))
        # This represents the predictability of the most likely outcome.
        max_prob = max(p0, p1)
        min_entropy = -math.log2(max_prob)

        print(f"\n--- Entropy Metrics (Bits of Entropy per Bit of Data) ---")
        print(f"Min-Entropy:     {min_entropy:.6f} (Crypto Safety Limit)")

        # 3. Calculate Required Compression for SHA-256
        # We want 256 bits of TRUE entropy.
        # Required Input = 256 / Entropy
        
        if min_entropy > 0:
            required_bits_min = math.ceil(256 / min_entropy)
            
            print(f"\n--- SHA-256 Seeding Requirements ---")
            print(f"Target: 256 bits of entropy")
            print(f"Using Min-Entropy (Safe): Need {required_bits_min} bits of video.")
            print(f"Recommended Hash Input Size: {math.ceil(required_bits_min * 1.1)} bits (adding 10% safety margin)")
        else:
            print("\nCRITICAL FAIL: Source has 0 entropy.")

    except FileNotFoundError:
        print(f"Error: File not found at {file_path}")

if __name__ == "__main__":
    analyze_entropy("output/bits.txt")