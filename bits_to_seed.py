#example execution line: python .\bits_to_seed.py .\output\bits.txt --hash sha256 --out-hex .\output\seed_hex.txt --out-bin .\output\seed.bin
# bash example: python ./bits_to_seed.py ./output/bits.txt --hash sha256 --out-hex ./output/seed_hex.txt --out-bin ./output/seed.bin
import hashlib
import argparse
import os
import sys

def bits_file_to_seed(
        bits_path: str, 
        output_bin: str, 
        output_hex_first: str,
        hash_alg: str = "sha256", 
        chunk_size_bits: int = 4096,
        initial_iv_hex: str = None,
        skip_first_n: int = 0
    ):
    """
    Read a text file of 0/1 bits (one long bitstring per line),
    convert to bytes, and hash to produce a cryptographic seed.
    Utilizes Chaining and Startup Trimming to eliminate bias.

    Logic:
    Seed[i] = Hash( Seed[i-1] || Raw_Chunk[i] )
    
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
    dropped_startup_seeds = 0
    last_chunk_data = None 
    first_seed_saved = False

    # --- CHAINING INITIALIZATION ---
    # If an IV is provided, use it, otherwise start with a null vector (32 bytes of zeros).
    if initial_iv_hex:
        prev_seed = bytes.fromhex(initial_iv_hex)
    else:
        prev_seed = b'\x00' * 32

    print(f"--- Processing {bits_path} ---")
    print(f"Chunk Size: {chunk_size_bits} bits | Chaining: Active | Skipping First: {skip_first_n}")
    
    os.makedirs(os.path.dirname(output_bin), exist_ok=True)
    os.makedirs(os.path.dirname(output_hex_first), exist_ok=True)

    with open(bits_path, "r") as f_in, \
         open(output_bin, "wb") as f_bin, \
         open(output_hex_first, "w") as f_hex:
        
        raw_bit_buffer = "" 
        
        for line in f_in:
            bits = "".join(c for c in line.strip() if c in ("0", "1"))
            raw_bit_buffer += bits
            
            # Process loop
            while len(raw_bit_buffer) >= chunk_size_bits:
                
                # 1. Slice the chunk
                current_chunk_str = raw_bit_buffer[:chunk_size_bits]
                raw_bit_buffer = raw_bit_buffer[chunk_size_bits:]
                
                # --- HEALTH CHECK 1: The "All Zero" Test ---
                # Need this because the system becomes a PRNG when the pendulum stops. We want a TRNG.
                if "1" not in current_chunk_str:
                    skipped_chunks += 1
                    continue 

                # --- HEALTH CHECK 2: The "Duplicate" Test ---
                # Need this for a similar reason: repeated frames like with stopping produce repeated chunks.
                if current_chunk_str == last_chunk_data:
                    skipped_chunks += 1
                    continue
                
                last_chunk_data = current_chunk_str

                # 2. Convert chunk to bytes
                byte_array = bytearray()
                for i in range(0, len(current_chunk_str), 8):
                    byte_chunk = current_chunk_str[i:i+8]
                    if len(byte_chunk) < 8:
                        byte_chunk = byte_chunk.ljust(8, '0')
                    byte_array.append(int(byte_chunk, 2))
                
                # 3. Hash (The Extractor with chaining)
                # Logic: New_Seed = Hash( Prev_Seed + New_Physics )
                hasher = hashlib.new(hash_alg)
                hasher.update(prev_seed)    # Feed previous state (IV)
                hasher.update(byte_array)   # Feed current physics
                seed = hasher.digest()      # Generate new seed
                
                # Update state for next loop
                prev_seed = seed

                # 4. Startup Trimming
                # Drop the first X seeds if requested (to remove video startup stillness)
                if dropped_startup_seeds < skip_first_n:
                    dropped_startup_seeds += 1
                    continue

                # 5. Write to NIST Stream
                f_bin.write(seed)
                
                # 6. Write Key Seed (First VALID saved seed only)
                if not first_seed_saved:
                    f_hex.write(hasher.hexdigest())
                    first_seed_saved = True
                
                total_seeds += 1

    # Print the final hash to stdout so the pipeline test script can grab it and pass it to the next video.
    print(f"FINAL_HASH_HEX: {prev_seed.hex()}")
    
    return total_seeds, skipped_chunks

def main():
    parser = argparse.ArgumentParser(description="Video to TRNG Stream Extractor")
    parser.add_argument("bits_file", type=str, help="Input raw bitstream file")
    parser.add_argument("--out-bin", type=str, default="output/seed_stream.bin")
    parser.add_argument("--out-hex", type=str, default="output/seed_hex.txt")
    parser.add_argument("--chunk-size", type=int, default=4096)
    parser.add_argument("--hash", type=str, default="sha256")
    parser.add_argument("--iv", type=str, default=None, help="Hex string of previous video's last hash")
    parser.add_argument("--skip-first", type=int, default=0, help="Discard first N seeds (startup transient)")

    args = parser.parse_args()

    try:
        seeds, skips = bits_file_to_seed(
            args.bits_file, 
            args.out_bin, 
            args.out_hex,
            args.hash, 
            args.chunk_size,
            args.iv,
            args.skip_first
        )
        print(f"\n--- Extraction Summary ---")
        print(f"Valid Seeds Generated: {seeds}")
        print(f"Health Failures (Skipped): {skips}")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()