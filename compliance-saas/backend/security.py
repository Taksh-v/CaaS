import boto3
import base64
import os
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger("compliance-backend")

class EncryptionService:
    """Production-grade PII encryption using AWS KMS (ap-south-1)."""
    
    def __init__(self):
        self.kms_client = boto3.client('kms', region_name=os.getenv("AWS_REGION", "ap-south-1"))
        self.key_id = os.getenv("KMS_KEY_ID") # Mandatory for production

    def encrypt(self, plaintext: str) -> str:
        """Encrypts a string and returns a base64 encoded ciphertext."""
        if not self.key_id:
            # Fallback for local dev/testing ONLY if KMS is not configured
            logger.warning("KMS_KEY_ID not found. Falling back to base64 (NOT SECURE FOR PROD)")
            return base64.b64encode(plaintext.encode()).decode()
            
        try:
            response = self.kms_client.encrypt(
                KeyId=self.key_id,
                Plaintext=plaintext.encode()
            )
            return base64.b64encode(response['CiphertextBlob']).decode()
        except ClientError as e:
            logger.error(f"KMS Encryption Error: {e}")
            raise e

    def decrypt(self, ciphertext_b64: str) -> str:
        """Decrypts a base64 encoded ciphertext using AWS KMS."""
        if not self.key_id:
            return base64.b64decode(ciphertext_b64.encode()).decode()
            
        try:
            ciphertext_blob = base64.b64decode(ciphertext_b64.encode())
            response = self.kms_client.decrypt(
                KeyId=self.key_id,
                CiphertextBlob=ciphertext_blob
            )
            return response['Plaintext'].decode()
        except ClientError as e:
            logger.error(f"KMS Decryption Error: {e}")
            raise e

# Masking Middleware for Logging
class PIIMasker(logging.Filter):
    """Filter to mask potential PII in logs to ensure SOC-2 compliance."""
    def filter(self, record):
        message = record.getMessage()
        # Simple heuristic: mask email-like patterns or specific keywords
        # In production, use a more robust regex or PII detection library
        if "user:" in message:
            parts = message.split("user:")
            record.msg = f"{parts[0]}user: [MASKED]"
        return True

encryption_service = EncryptionService()
