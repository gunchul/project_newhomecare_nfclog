"""
AES Key Generator for NTAG 424 DNA Tags

This script generates a secure random AES-128 key for use with NTAG 424 DNA tags.
"""

import secrets


def generate_aes_key():
    """Generate a secure random AES-128 key (16 bytes = 32 hex characters)"""
    return secrets.token_hex(16)


def main():
    print("=" * 60)
    print("NTAG 424 DNA AES Key Generator")
    print("=" * 60)
    print()
    
    num_keys = int(input("How many keys do you need? "))
    print()
    
    for i in range(num_keys):
        key = generate_aes_key()
        print(f"Key {i+1}: {key}")
    
    print()
    print("=" * 60)
    print("IMPORTANT:")
    print("- Store these keys securely")
    print("- Enter them in the Admin Dashboard when registering tags")
    print("- Use the same key when programming the physical NFC tag")
    print("=" * 60)


if __name__ == "__main__":
    main()
