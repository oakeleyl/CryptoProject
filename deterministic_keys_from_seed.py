#dependency: pip install cryptography
#example execution line: python .\deterministic_keys_from_seed.py
# bash example: python ./deterministic_keys_from_seed.py
import os
from typing import Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519


def load_seed_from_hex(path: str) -> bytes:
    """Load your 256-bit seed from seed_hex.txt."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Seed hex file not found: {path}")

    with open(path, "r") as f:
        seed_hex = f.read().strip()

    if any(c not in "0123456789abcdefABCDEF" for c in seed_hex):
        raise ValueError("Seed file does not look like pure hex.")

    seed_bytes = bytes.fromhex(seed_hex)
    return seed_bytes


def hkdf_expand(seed: bytes, info: bytes, length: int = 32) -> bytes:
    """
    Use HKDF-SHA256 to deterministically derive `length` bytes
    from the given seed and context string `info`.
    """
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=length,
        salt=None,           # could add salt if you want
        info=info,           # context label: makes different keys independent
    )
    return hkdf.derive(seed)


def make_ed25519_from_seed(seed: bytes):
    """
    Deterministically derive an Ed25519 keypair from the seed.
    """
    sk_bytes = hkdf_expand(seed, b"double-pendulum-ed25519", length=32)
    private_key = ed25519.Ed25519PrivateKey.from_private_bytes(sk_bytes)
    public_key = private_key.public_key()
    return private_key, public_key


def make_x25519_from_seed(seed: bytes):
    """
    Deterministically derive an X25519 keypair from the seed.
    """
    sk_bytes = hkdf_expand(seed, b"double-pendulum-x25519", length=32)
    private_key = x25519.X25519PrivateKey.from_private_bytes(sk_bytes)
    public_key = private_key.public_key()
    return private_key, public_key


def to_pem(private_key, public_key) -> Tuple[bytes, bytes]:
    """
    Serialize keys to PEM (for printing or saving to files).
    """
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),  # no password
    )

    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return priv_pem, pub_pem


def main():
    seed_path = os.path.join("output", "seed_hex.txt")
    print(f"Loading seed from: {seed_path}")
    seed = load_seed_from_hex(seed_path)
    print(f"Seed length: {len(seed) * 8} bits\n")

    # ---- Ed25519 keypair (signing) ----
    ed_priv, ed_pub = make_ed25519_from_seed(seed)
    ed_priv_pem, ed_pub_pem = to_pem(ed_priv, ed_pub)

    print("[Ed25519] Deterministic signing keypair derived from video seed")
    print("Private key (PEM):")
    print(ed_priv_pem.decode())

    print("Public key (PEM):")
    print(ed_pub_pem.decode())

    # Optionally save them to files
    os.makedirs("keys", exist_ok=True)
    with open(os.path.join("keys", "ed25519_private.pem"), "wb") as f:
        f.write(ed_priv_pem)
    with open(os.path.join("keys", "ed25519_public.pem"), "wb") as f:
        f.write(ed_pub_pem)

    print("Saved Ed25519 keys to keys/ed25519_private.pem and keys/ed25519_public.pem\n")

    # ---- X25519 keypair (key exchange) ----
    x_priv, x_pub = make_x25519_from_seed(seed)
    x_priv_pem, x_pub_pem = to_pem(x_priv, x_pub)

    print("[X25519] Deterministic key-exchange keypair derived from video seed")
    print("Private key (PEM):")
    print(x_priv_pem.decode())

    print("Public key (PEM):")
    print(x_pub_pem.decode())

    with open(os.path.join("keys", "x25519_private.pem"), "wb") as f:
        f.write(x_priv_pem)
    with open(os.path.join("keys", "x25519_public.pem"), "wb") as f:
        f.write(x_pub_pem)

    print("Saved X25519 keys to keys/x25519_private.pem and keys/x25519_public.pem\n")

    print("Re-running this script with the SAME seed_hex.txt will always give the SAME keys.")
    print("Changing the video (or seed) will give completely different keypairs.")


if __name__ == "__main__":
    main()
