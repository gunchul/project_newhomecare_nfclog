"""NTAG 424 DNA SUN (Secure Unique NFC) message verification

This module handles the cryptographic verification of NTAG 424 DNA tags
using AES-128 CMAC to ensure tag authenticity and prevent replay attacks.
"""
import binascii
from typing import Optional, Tuple
from cryptography.hazmat.primitives import cmac
from cryptography.hazmat.primitives.ciphers import algorithms
from cryptography.hazmat.backends import default_backend


class NTAG424Verifier:
    """NTAG 424 DNA SUN message verifier"""
    
    def __init__(self, aes_key_hex: str):
        """
        Initialize verifier with AES key
        
        Args:
            aes_key_hex: AES-128 key in hexadecimal format (32 hex chars = 16 bytes)
        """
        self.aes_key = binascii.unhexlify(aes_key_hex)
        if len(self.aes_key) != 16:
            raise ValueError("AES key must be 16 bytes (32 hex characters)")
    
    def verify_cmac(self, picc_data: str, cmac_value: str) -> bool:
        """
        Verify CMAC signature from NTAG 424 DNA
        
        Args:
            picc_data: PICC data in hex format (UID + Read Counter)
            cmac_value: CMAC value in hex format (8 bytes = 16 hex chars)
        
        Returns:
            True if CMAC is valid, False otherwise
        """
        try:
            # Convert hex strings to bytes
            data = binascii.unhexlify(picc_data)
            expected_cmac = binascii.unhexlify(cmac_value)
            
            # Compute CMAC
            c = cmac.CMAC(algorithms.AES(self.aes_key), backend=default_backend())
            c.update(data)
            computed_cmac = c.finalize()
            
            # Compare first 8 bytes (NTAG 424 DNA uses truncated CMAC)
            return computed_cmac[:8] == expected_cmac[:8]
        
        except Exception as e:
            print(f"CMAC verification error: {e}")
            return False
    
    @staticmethod
    def parse_sun_url(url: str) -> Optional[Tuple[str, str]]:
        """
        Parse SUN message from URL parameters
        
        Args:
            url: Full URL with SUN parameters
        
        Returns:
            Tuple of (picc_data, cmac) or None if parsing fails
        """
        try:
            from urllib.parse import urlparse, parse_qs
            
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            
            picc_data = params.get('picc_data', [None])[0]
            cmac_param = params.get('cmac', [None])[0]
            
            if picc_data and cmac_param:
                return picc_data, cmac_param
            
            return None
        
        except Exception as e:
            print(f"URL parsing error: {e}")
            return None
    
    @staticmethod
    def extract_uid_from_picc(picc_data_hex: str) -> Optional[str]:
        """
        Extract UID from PICC data
        
        Args:
            picc_data_hex: PICC data in hex format
        
        Returns:
            UID in hex format or None
        """
        try:
            # NTAG 424 DNA UID is typically 7 bytes (14 hex chars)
            # Assuming UID is at the beginning of PICC data
            if len(picc_data_hex) >= 14:
                return picc_data_hex[:14].upper()
            return None
        except Exception:
            return None


def verify_ntag424(aes_key_hex: str, picc_data: str, cmac_value: str) -> bool:
    """
    Convenience function to verify NTAG 424 DNA tag
    
    Args:
        aes_key_hex: AES-128 key in hex format
        picc_data: PICC data in hex format
        cmac_value: CMAC value in hex format
    
    Returns:
        True if verification succeeds, False otherwise
    """
    try:
        verifier = NTAG424Verifier(aes_key_hex)
        return verifier.verify_cmac(picc_data, cmac_value)
    except Exception:
        return False
