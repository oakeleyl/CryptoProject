#example execution line: python .\bits_to_seed.py .\output\bits.txt --hash sha256 --out-hex .\output\seed_hex.txt --out-bin .\output\seed.bin
import hashlib
import argparse
import os


def bits_file_to_seed(bits_path: str, hash_alg: str = "sha256"):
    """
    Read a text file of 0/1 bits (one long bitstring per line),
    convert to bytes, and hash to produce a cryptographic seed.

    - bits_path: path to bits.txt (output from video_to_bits.py)
    - hash_alg: name of hash algorithm (default: sha256)
    """

    if not os.path.exists(bits_path):
        raise FileNotFoundError(f"Bits file not found: {bits_path}")

    hasher = hashlib.new(hash_alg)

    bit_buffer = ""  # carries leftover bits between lines

    with open(bits_path, "r") as f:
        for line in f:
            # Keep only '0' and '1' characters
            bits = "".join(c for c in line.strip() if c in ("0", "1"))
            if not bits:
                continue

            bit_buffer += bits

            # Process as many full bytes (8 bits) as we can
            while len(bit_buffer) >= 8:
                byte_bits = bit_buffer[:8]
                bit_buffer = bit_buffer[8:]
                byte_value = int(byte_bits, 2)
                hasher.update(bytes([byte_value]))

    # If there are leftover bits, pad with zeros on the right and use them
    if bit_buffer:
        padded = bit_buffer.ljust(8, "0")  # e.g. '101' -> '10100000'
        byte_value = int(padded, 2)
        hasher.update(bytes([byte_value]))

    digest = hasher.digest()
    hex_digest = hasher.hexdigest()

    return digest, hex_digest


def main():
    parser = argparse.ArgumentParser(
        description="Convert a bits.txt file into a cryptographic seed via hashing."
    )
    parser.add_argument(
        "bits_file",
        type=str,
        help="Path to the bits.txt file generated from the video.",
    )
    parser.add_argument(
        "--hash",
        type=str,
        default="sha256",
        help="Hash algorithm (default: sha256). Examples: sha256, sha512, blake2b, sha3_256",
    )
    parser.add_argument(
        "--out-hex",
        type=str,
        default="seed_hex.txt",
        help="File to save the hex-encoded seed (default: seed_hex.txt).",
    )
    parser.add_argument(
        "--out-bin",
        type=str,
        default="seed.bin",
        help="File to save the raw binary seed (default: seed.bin).",
    )

    args = parser.parse_args()

    seed_bytes, seed_hex = bits_file_to_seed(args.bits_file, args.hash)

    # Save hex and binary
    with open(args.out_hex, "w") as f_hex:
        f_hex.write(seed_hex + "\n")

    with open(args.out_bin, "wb") as f_bin:
        f_bin.write(seed_bytes)

    print(f"Hash algorithm: {args.hash}")
    print(f"Seed length: {len(seed_bytes) * 8} bits")
    print(f"Seed (hex): {seed_hex}")
    print(f"Saved hex seed to: {args.out_hex}")
    print(f"Saved binary seed to: {args.out_bin}")


if __name__ == "__main__":
    main()
