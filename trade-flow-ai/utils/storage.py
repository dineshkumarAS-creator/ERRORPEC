import httpx
from typing import Optional
import os
from config import settings

class SupabaseStorage:
    """Supabase Storage client with simple upload/get-signed-url/delete helpers."""

    def __init__(self):
        self.supabase_url = settings.SUPABASE_URL.rstrip("/")
        self.supabase_key = settings.SUPABASE_KEY
        self.bucket = settings.STORAGE_BUCKET

    def upload_file(self, file_path: str, storage_path: str, content_type: str = "application/octet-stream") -> str:
        """
        Upload file to Supabase Storage via the REST API.
        Returns: Public URL (public object path)
        """
        if not self.supabase_url or not self.supabase_key:
            raise RuntimeError("Supabase URL or KEY not configured in settings")

        headers = {
            "Authorization": f"Bearer {self.supabase_key}",
            "Content-Type": content_type
        }

        with open(file_path, "rb") as f:
            file_content = f.read()

        # Supabase Storage API endpoint for uploading objects
        url = f"{self.supabase_url}/storage/v1/object/{self.bucket}/{storage_path}"

        response = httpx.put(url, headers=headers, content=file_content, timeout=60.0)

        if response.status_code in (200, 201):
            # Return public URL (public path pattern)
            return f"{self.supabase_url}/storage/v1/object/public/{self.bucket}/{storage_path}"
        else:
            raise Exception(f"Upload failed ({response.status_code}): {response.text}")

    def get_signed_url(self, storage_path: str, expires_in: int = 3600) -> str:
        """
        Get a signed URL for private file access using Supabase Storage sign endpoint.
        Returns: signed URL string
        """
        if not self.supabase_url or not self.supabase_key:
            raise RuntimeError("Supabase URL or KEY not configured in settings")

        headers = {"Authorization": f"Bearer {self.supabase_key}"}
        url = f"{self.supabase_url}/storage/v1/object/sign/{self.bucket}/{storage_path}"
        params = {"expiresIn": expires_in}

        response = httpx.post(url, headers=headers, params=params, timeout=20.0)

        if response.status_code == 200:
            data = response.json()
            # Supabase returns signedURL as absolute or relative; prefer absolute when present
            signed = data.get("signedURL") or data.get("signed_url")
            if signed and signed.startswith("http"):
                return signed
            # If relative, prefix base url
            return f"{self.supabase_url}{signed}"
        else:
            raise Exception(f"Failed to get signed URL ({response.status_code}): {response.text}")

    def delete_file(self, storage_path: str) -> bool:
        """
        Delete object from Supabase storage.
        Returns: True if delete returned 200/204
        """
        if not self.supabase_url or not self.supabase_key:
            raise RuntimeError("Supabase URL or KEY not configured in settings")

        headers = {"Authorization": f"Bearer {self.supabase_key}"}
        url = f"{self.supabase_url}/storage/v1/object/{self.bucket}/{storage_path}"

        response = httpx.delete(url, headers=headers, timeout=20.0)
        return response.status_code in (200, 204)


# Singleton instance
storage_client = SupabaseStorage()


def upload_to_supabase(file_path: str, storage_path: str, content_type: str = "application/octet-stream") -> str:
    """Convenience function for uploading files"""
    return storage_client.upload_file(file_path, storage_path, content_type)


def get_signed_url(storage_path: str, expires_in: int = 3600) -> str:
    """Convenience function for getting signed URLs"""
    return storage_client.get_signed_url(storage_path, expires_in)
