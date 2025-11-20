# dependencies: pip install opencv-python numpy
# example execution line: python .\video_to_bits.py input\IMG_4492.MOV output\bits.txt --threshold 0.5 --scale 0.25 --frame-step 5
# bash example: python ./video_to_bits.py input/IMG_4492.MOV output/bits.txt --threshold 0.5 --scale 0.25 --frame-step 5
import cv2
print("SCRIPT STARTED")
import numpy as np
import argparse
import os


def video_to_binary(
    input_path: str,
    output_path: str,
    threshold: float = 0.5,
    scale: float = 1.0,
    frame_step: int = 1,
) -> None:
    """
    Convert a video to a text file of binary strings.

    - input_path: path to input video file (e.g., .mp4)
    - output_path: path to output .txt file
    - threshold: in [0,1]; pixels with intensity <= threshold are mapped to 1 (dark)
                 pixels > threshold are mapped to 0 (light)
    - scale: resize factor for frames (1.0 = original size, 0.5 = half width & height)
    - frame_step: use every frame_step-th frame (1 = all frames, 2 = every other frame)
    """
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video file: {input_path}")

    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    frame_bits = []
    frame_index = 0
    frame_counter = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Finished. Total frames:", frame_counter)
            break  # end of video
        if frame_counter % 20 == 0:
            print("Processing frame:", frame_counter)
        frame_counter +=1

        # Skip frames to reduce data size if requested
        if frame_index % frame_step != 0:
            frame_index += 1
            continue

        # Convert BGR -> grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Optional downscale to reduce pixel count
        if scale != 1.0:
            new_width = int(gray.shape[1] * scale)
            new_height = int(gray.shape[0] * scale)
            gray = cv2.resize(gray, (new_width, new_height), interpolation=cv2.INTER_AREA)

        # Normalize to [0,1]
        normalized = gray.astype(np.float32) / 255.0

        # Darker pixels → smaller numbers.
        # According to your spec: "about 50% opacity = 1", and based on darkness.
        # So: 1 if pixel is dark (<= threshold), 0 otherwise.
        bits_array = (normalized <= threshold).astype(np.uint8)

        # Flatten frame to 1D, turn into string like "010101..."
        bits_str = "".join(bits_array.flatten().astype(str))

        frame_bits.append(bits_str)
        frame_index += 1

    cap.release()

    # Write one frame per line
    with open(output_path, "w") as f:
        for line in frame_bits:
            f.write(line + "\n")

    print(f"Wrote {len(frame_bits)} frames of bits to: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert a video (double pendulum) into a text file of binary strings."
    )
    parser.add_argument(
        "input_video",
        type=str,
        help="Path to the input video file (e.g. input/pendulum.mp4)",
    )
    parser.add_argument(
        "output_txt",
        type=str,
        help="Path to the output text file (e.g. output/bits.txt)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Threshold in [0,1]; darker than this becomes 1 (default: 0.5).",
    )
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="Scale factor for resizing frames (default: 1.0 = no resize).",
    )
    parser.add_argument(
        "--frame-step",
        type=int,
        default=1,
        help="Use every Nth frame (default: 1 = use all frames).",
    )

    args = parser.parse_args()

    video_to_binary(
        input_path=args.input_video,
        output_path=args.output_txt,
        threshold=args.threshold,
        scale=args.scale,
        frame_step=args.frame_step,
    )


if __name__ == "__main__":
    main()
