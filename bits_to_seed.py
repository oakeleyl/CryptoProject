#example execution line: python .\bits_to_seed.py .\output\bits.txt --hash sha256 --out-hex .\output\seed_hex.txt --out-bin .\output\seed.bin
# bash example: python ./bits_to_seed.py ./output/bits.txt --hash sha256 --out-hex ./output/seed_hex.txt --out-bin ./output/seed.bin
import hashlib
import argparse
import os


def bits_file_to_seed(bits_path: str, output_bin: str, output_hex: str, hash_alg: str = "sha256", chunk_size_bits: int = 4096):
    """
    Read a text file of 0/1 bits (one long bitstring per line),
    convert to bytes, and hash to produce a cryptographic seed.

    - bits_path: path to bits.txt (output from video_to_bits.py)
    - output_bin: path to output binary seed file (for testing)
    - output_hex: path to output first seed in hex (for key generation)
    - hash_alg: name of hash algorithm (default: sha256)
    - chunk_size_bits: number of bits to read per chunk (default: 4096)
    """

    if not os.path.exists(bits_path):
        raise FileNotFoundError(f"Bits file not found: {bits_path}")

    total_seeds = 0
    skipped_chunks = 0
    last_chunk_data = None # To check for repeats

    print(f"--- Processing {bits_path} ---")

    first_seed_saved = False
    
    with open(bits_path, "r") as f_in, open(output_bin, "wb") as f_out, open(output_hex, "w") as f_hex:
        
        raw_bit_buffer = "" 
        
        for line in f_in:
            bits = "".join(c for c in line.strip() if c in ("0", "1"))
            raw_bit_buffer += bits
            
            while len(raw_bit_buffer) >= chunk_size_bits:
                
                # 1. Slice the chunk
                current_chunk_str = raw_bit_buffer[:chunk_size_bits]
                raw_bit_buffer = raw_bit_buffer[chunk_size_bits:]
                
                # --- HEALTH CHECK 1: The "All Zero" Test ---
                if "1" not in current_chunk_str:
                    # This chunk has no entropy.
                    skipped_chunks += 1
                    continue 

                # --- HEALTH CHECK 2: The "Duplicate" Test ---
                # (If the pendulum is stuck in a loop)
                if current_chunk_str == last_chunk_data:
                    skipped_chunks += 1
                    continue
                
                last_chunk_data = current_chunk_str

                # 2. Convert to bytes
                byte_array = bytearray()
                for i in range(0, len(current_chunk_str), 8):
                    byte_chunk = current_chunk_str[i:i+8].ljust(8, '0')
                    byte_array.append(int(byte_chunk, 2))
                
                # 3. Hash (Extractor)
                hasher = hashlib.new(hash_alg)
                hasher.update(byte_array)
                seed = hasher.digest()
                
                f_out.write(seed)
                total_seeds += 1

                if not first_seed_saved:
                    f_hex.write(hasher.hexdigest())
                    first_seed_saved = True

    return total_seeds, skipped_chunks

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bits_file", type=str)
    parser.add_argument("--hash", type=str, default="sha256")
    parser.add_argument("--out-bin", type=str, default="output/seed.bin")
    parser.add_argument("--out-hex", type=str, default="output/seed_hex.txt") 
    parser.add_argument("--chunk-size", type=int, default=4096) 
    args = parser.parse_args()

    seeds, skips = bits_file_to_seed(args.bits_file, args.out_bin, args.out_hex, chunk_size_bits=args.chunk_size)

    print(f"Extraction Complete.")
    print(f"Valid Seeds Generated: {seeds}")
    print(f"Dead/Duplicate Chunks Skipped: {skips}") # Include this metric in your report!

if __name__ == "__main__":
    main()
