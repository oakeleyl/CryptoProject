import os
import glob
import subprocess
import sys
import shutil
import re

# --- CONFIGURATION ---
INPUT_DIR = "./input"
OUTPUT_DIR = "./output"
VIDEO_EXT = ".MOV"
MASTER_BIN = os.path.join(OUTPUT_DIR, "master_seed.bin")

# How many seeds to drop from the start of EVERY video 
# (Assumes ~2 seconds of startup stillness/adjusting)
SKIP_FIRST_N = 2 

# Script paths
VIDEO_SCRIPT = "./video_to_bits.py"
SEED_SCRIPT = "./bits_to_seed.py"

def check_tools():
    """Checks if ENT and RNGTEST are installed."""
    missing = []
    if shutil.which("ent") is None:
        missing.append("ent")
    if shutil.which("rngtest") is None:
        missing.append("rngtest (rng-tools)")
    
    if missing:
        print(f"  MISSING TOOLS: {', '.join(missing)}")
        print("Please run: sudo apt-get install ent rng-tools")
        sys.exit(1)

def run_command(cmd, capture_output=False):
    """Runs a shell command."""
    try:
        if capture_output:
            return subprocess.check_output(cmd, shell=True).decode()
        else:
            subprocess.run(cmd, shell=True, check=True)
            return True
    except subprocess.CalledProcessError as e:
        print(f"  Error running command: {cmd}")
        print(e)
        return False

def parse_ent_output(output_str):
    for line in output_str.split('\n'):
        if "Entropy =" in line:
            return line.strip()
    return "Entropy not found"

def main():
    check_tools()
    
    if os.path.exists(MASTER_BIN):
        os.remove(MASTER_BIN)
        
    videos = glob.glob(os.path.join(INPUT_DIR, f"*{VIDEO_EXT}"))
    # Sort videos to ensure deterministic processing order
    videos.sort() 
    
    if not videos:
        print(f"No {VIDEO_EXT} files found in {INPUT_DIR}")
        return

    print(f"Found {len(videos)} videos. Starting pipeline with CHAINING...\n")

    # Initialize the IV for the very first video (32 bytes of zeros)
    current_chain_iv = "00" * 32

    for video_path in videos:
        video_name = os.path.basename(video_path)
        print(f"===================================================")
        print(f"  PROCESSING: {video_name}")
        print(f"===================================================")

        bits_file = os.path.join(OUTPUT_DIR, "bits.txt")
        seed_bin = os.path.join(OUTPUT_DIR, "seed.bin")
        seed_hex = os.path.join(OUTPUT_DIR, "seed_hex.txt")

        # 2. Run video_to_bits.py
        print(f"--> Generating bitstream...")
        cmd_bits = (
            f"python {VIDEO_SCRIPT} \"{video_path}\" \"{bits_file}\" "
            f"--threshold 0.5 --scale 0.25 --frame-step 5"
        )
        if not run_command(cmd_bits): continue

        # 3. Run bits_to_seed_stream.py (The Extractor with Chaining)
        print(f"--> Extracting seeds (Chained IV)...")
        cmd_seeds = (
            f"python {SEED_SCRIPT} \"{bits_file}\" "
            f"--hash sha256 --out-bin \"{seed_bin}\" --out-hex \"{seed_hex}\" "
            f"--iv \"{current_chain_iv}\" --skip-first {SKIP_FIRST_N}"
        )
        
        output_log = run_command(cmd_seeds, capture_output=True)
        if not output_log:
            print("  Extractor failed.")
            continue
            
        print(output_log) # Show the extractor log
        
        # Extract the Final Hash for the next loop
        match = re.search(r"FINAL_HASH_HEX: ([a-f0-9]+)", output_log)
        if match:
            new_iv = match.group(1)
            print(f"  Chain Link Established. Next IV: {new_iv[:8]}...")
            current_chain_iv = new_iv
        else:
            print("WARNING: Could not find Final Hash. Chaining might be broken.")

        # 4. Run ENT (Statistical Test 1)
        print(f"--> Running ENT test...")
        try:
            result = subprocess.check_output(f"ent \"{seed_bin}\"", shell=True).decode()
            entropy_line = parse_ent_output(result)
            print(f"    [ENT RESULT] {entropy_line}")
            if "Chi-square distribution" in result:
                 print(f"    [ENT CHI-SQ] (See final master stats)")
        except subprocess.CalledProcessError:
            print("    ENT Failed to run.")

        # 5. Run rngtest (Statistical Test 2 - FIPS 140-2)
        print(f"--> Running rngtest (FIPS 140-2)...")
        try:
            rng_cmd = f"cat \"{seed_bin}\" | rngtest -c 1000 2>&1"
            rng_output = subprocess.check_output(rng_cmd, shell=True).decode()
            
            success = "0"
            failures = "0"
            for line in rng_output.split('\n'):
                if "successes" in line: 
                    parts = line.split(':')
                    if len(parts) > 1: success = parts[-1].strip()
                if "failures" in line: 
                    parts = line.split(':')
                    if len(parts) > 1: failures = parts[-1].strip()
            
            print(f"    [RNGTEST] Success: {success} | Failures: {failures}")
            if failures.isdigit() and int(failures) > 0:
                print("    WARNING: Some blocks failed FIPS 140-2!")
                
        except subprocess.CalledProcessError:
            print("      rngtest failed (File too small for 1000 blocks?)")

        # 6. Append to Master File
        print(f"--> Appending to Master Seed Pool...")
        with open(seed_bin, "rb") as f_src:
            with open(MASTER_BIN, "ab") as f_dst:
                shutil.copyfileobj(f_src, f_dst)
        
        print(f"  Video {video_name} complete.\n")

    print("===================================================")
    print("  PIPELINE FINISHED")
    print(f"Global Combined Output: {MASTER_BIN}")
    print("===================================================")
    
    if os.path.exists(MASTER_BIN) and os.path.getsize(MASTER_BIN) > 0:
        print("running Final Stats on MASTER POOL:")
        os.system(f"ent {MASTER_BIN}")
    else:
        print("Master bin is empty.")

if __name__ == "__main__":
    main()