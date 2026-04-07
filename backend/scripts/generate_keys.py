"""Generate RSA key pair for JWT RS256 signing."""
import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_rsa_keys(output_dir: str = "keys") -> None:
    os.makedirs(output_dir, exist_ok=True)
    private_key_path = os.path.join(output_dir, "private.pem")
    public_key_path = os.path.join(output_dir, "public.pem")

    if os.path.exists(private_key_path):
        print(f"Keys already exist at {output_dir}/. Skipping generation.")
        return

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    with open(private_key_path, "wb") as f:
        f.write(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )

    public_key = private_key.public_key()
    with open(public_key_path, "wb") as f:
        f.write(
            public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )

    print(f"RSA keys generated at {output_dir}/")


if __name__ == "__main__":
    generate_rsa_keys()
