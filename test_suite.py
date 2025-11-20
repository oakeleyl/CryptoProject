# Requires shell terminal with ent and rngtest installed.
# Debian/Ubuntu: sudo apt-get install ent rng-tools
# bash example execution: python ./test_suite.py

import os
import glob
import subprocess
import sys
import shutil

INPUT_DIR = "./input"
OUTPUT_DIR = "./output"
VIDEO_EXT = ".MOV"
MASTER_BIN = os.path.join(OUTPUT_DIR, "master_seed.bin")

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
        print(f"MISSING TOOLS: {', '.join(missing)}")
        print("Please run: sudo apt-get install ent rng-tools")
        sys.exit(1)

def run_command(cmd):
    """Runs a shell command and returns True if successful."""
    try:
        subprocess.run(cmd, shell=True, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {cmd}")
        print(e)
        return False

def parse_ent_output(output_str):
    """Simple parser to extract Entropy from ENT output."""
    for line in output_str.split('\n'):
        if "Entropy =" in line:
            return line.strip()
    return "Entropy not found"

def main():
    check_tools()
    
    # Clear previous master bin if exists
    if os.path.exists(MASTER_BIN):
        os.remove(MASTER_BIN)
        
    # Find videos
    videos = glob.glob(os.path.join(INPUT_DIR, f"*{VIDEO_EXT}"))
    if not videos:
        print(f"No {VIDEO_EXT} files found in {INPUT_DIR}")
        return

    print(f"Found {len(videos)} videos. Starting pipeline...\n")

    for video_path in videos:
        video_name = os.path.basename(video_path)
        print(f"===================================================")
        print(f"PROCESSING: {video_name}")
        print(f"===================================================")

        # 1. Define temporary filenames for this specific video
        bits_file = os.path.join(OUTPUT_DIR, "bits.txt") # Overwritten each time
        seed_bin = os.path.join(OUTPUT_DIR, "seed.bin")  # Overwritten each time
        seed_hex = os.path.join(OUTPUT_DIR, "seed_hex.txt") # Overwritten each time

        # 2. Run video_to_bits.py
        print(f"--> Generating bitstream...")
        cmd_bits = (
            f"python {VIDEO_SCRIPT} \"{video_path}\" \"{bits_file}\" "
            f"--threshold 0.5 --scale 0.25 --frame-step 5"
        )
        if not run_command(cmd_bits): continue

        # 3. Run bits_to_seed.py (The Extractor)
        print(f"--> Extracting seeds (SHA-256)...")
        cmd_seeds = (
            f"python {SEED_SCRIPT} \"{bits_file}\" "
            f"--hash sha256 --out-bin \"{seed_bin}\" --out-hex \"{seed_hex}\""
        )
        if not run_command(cmd_seeds): continue

        # 4. Run ENT (Statistical Test 1)
        print(f"--> Running ENT test...")
        try:
            # Capture output to print just the relevant line
            result = subprocess.check_output(f"ent \"{seed_bin}\"", shell=True).decode()
            entropy_line = parse_ent_output(result)
            print(f"    [ENT RESULT] {entropy_line}")
            # Check for Chi-Square issues
            if "Chi-square distribution" in result:
                 print(f"    [ENT CHI-SQ] See full log for Chi-Square.")
        except subprocess.CalledProcessError:
            print("    ENT Failed to run.")

        # 5. Run rngtest (Statistical Test 2 - FIPS 140-2)
        print(f"--> Running rngtest (FIPS 140-2)...")
        # rngtest reads from stdin, so cat the file into it
        try:
            rng_cmd = f"cat \"{seed_bin}\" | rngtest -c 1000 2>&1"
            rng_output = subprocess.check_output(rng_cmd, shell=True).decode()
            
            # Parse Success/Failures
            success = "0"
            failures = "0"
            for line in rng_output.split('\n'):
                if "successes" in line: 
                    parts = line.split(':')
                    if len(parts) > 1:
                        success = parts[-1].strip()
                if "failures" in line: 
                    parts = line.split(':')
                    if len(parts) > 1:
                        failures = parts[-1].strip()
            
            print(f"    [RNGTEST] Success: {success} | Failures: {failures}")
            if int(failures) > 0:
                print("    WARNING: Some blocks failed FIPS 140-2")
        except subprocess.CalledProcessError:
            print("    rngtest failed")

        # 6. Append to Master File
        print(f"--> Appending to Master Seed Pool...")
        with open(seed_bin, "rb") as f_src:
            with open(MASTER_BIN, "ab") as f_dst:
                shutil.copyfileobj(f_src, f_dst)
        
        print(f"  Video {video_name} complete.\n")

    print("===================================================")
    print("PIPELINE FINISHED")
    print(f"Global Combined Output: {MASTER_BIN}")
    print("===================================================")
    
    # Optional: Run tests on the master file
    if os.path.exists(MASTER_BIN) and os.path.getsize(MASTER_BIN) > 0:
        print("running Final Stats on MASTER POOL:")
        os.system(f"ent {MASTER_BIN}")
    else:
        print("Master bin is empty. Something went wrong.")

if __name__ == "__main__":
    main()