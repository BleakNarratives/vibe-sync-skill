"""
Key Vault - Secure API key storage with sharing capabilities
"""

import os
import json
import base64
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass, field
import yaml

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

from .identity_manager import get_identity_manager


@dataclass
class APIKey:
    """Represents an API key for a service."""
    service: str
    key: str
    is_shared: bool = False
    environment: str = "default"
    description: str = ""
    created_at: str = ""
    updated_at: str = ""
    usage_count: int = 0
    last_used: str = ""
    shared_with: List[str] = field(default_factory=list)  # Device IDs


@dataclass
class KeyUsage:
    """Tracks usage of an API key."""
    service: str
    device_id: str
    timestamp: str
    operation: str
    success: bool


class KeyVault:
    """
    Securely stores and manages API keys with sharing capabilities.
    
    Features:
    - Encrypted storage of API keys
    - Per-service key management
    - Shared and local key distinction
    - Usage tracking
    - Device-specific access control
    """
    
    SYNC_DIR = Path.home() / ".vibe" / "sync"
    VAULT_FILE = SYNC_DIR / "vault.enc"
    USAGE_FILE = SYNC_DIR / "key_usage.yaml"
    
    def __init__(self):
        """Initialize the Key Vault."""
        self._ensure_sync_dir()
        self.identity_manager = get_identity_manager()
        self._encryption_key = self._get_encryption_key()
        self._fernet = None
        
        if self._encryption_key:
            self._fernet = Fernet(self._encryption_key)
    
    def _ensure_sync_dir(self):
        """Ensure the sync directory exists."""
        self.SYNC_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.SYNC_DIR, 0o700)
        except:
            pass
    
    def _get_encryption_key(self) -> Optional[bytes]:
        """Get or create the encryption key."""
        # Try to get from identity manager
        if self.identity_manager.encryption_key:
            # It's stored as a string, convert to bytes
            key = self.identity_manager.encryption_key
            # Pad or truncate to 32 bytes for Fernet
            if len(key) < 32:
                key = key.ljust(32, '=')[:32]
            else:
                key = key[:32]
            return base64.urlsafe_b64encode(key.encode())
        
        return None
    
    def _derive_key(self, password: str, salt: bytes) -> bytes:
        """Derive a key from a password using PBKDF2."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=480000,
            backend=default_backend()
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))
    
    def _encrypt(self, data: str) -> str:
        """Encrypt data using Fernet symmetric encryption."""
        if not self._fernet:
            raise RuntimeError("Encryption not initialized")
        return self._fernet.encrypt(data.encode()).decode()
    
    def _decrypt(self, encrypted_data: str) -> str:
        """Decrypt data using Fernet symmetric encryption."""
        if not self._fernet:
            raise RuntimeError("Encryption not initialized")
        try:
            return self._fernet.decrypt(encrypted_data.encode()).decode()
        except InvalidToken:
            raise ValueError("Invalid encryption key or corrupted data")
    
    def _load_vault(self) -> Dict[str, APIKey]:
        """Load the encrypted vault from disk."""
        if not self.VAULT_FILE.exists():
            return {}
        
        try:
            with open(self.VAULT_FILE, 'r') as f:
                encrypted = f.read()
            
            if not encrypted.strip():
                return {}
            
            decrypted = self._decrypt(encrypted)
            data = json.loads(decrypted)
            
            vault = {}
            for service, key_data in data.items():
                vault[service] = APIKey(
                    service=service,
                    key=key_data.get('key', ''),
                    is_shared=key_data.get('is_shared', False),
                    environment=key_data.get('environment', 'default'),
                    description=key_data.get('description', ''),
                    created_at=key_data.get('created_at', ''),
                    updated_at=key_data.get('updated_at', ''),
                    usage_count=key_data.get('usage_count', 0),
                    last_used=key_data.get('last_used', ''),
                    shared_with=key_data.get('shared_with', []),
                )
            return vault
        except Exception as e:
            print(f"Warning: Could not load vault: {e}")
            return {}
    
    def _save_vault(self, vault: Dict[str, APIKey]):
        """Save the encrypted vault to disk."""
        data = {}
        for service, key in vault.items():
            data[service] = {
                'key': key.key,
                'is_shared': key.is_shared,
                'environment': key.environment,
                'description': key.description,
                'created_at': key.created_at,
                'updated_at': key.updated_at,
                'usage_count': key.usage_count,
                'last_used': key.last_used,
                'shared_with': key.shared_with,
            }
        
        encrypted = self._encrypt(json.dumps(data))
        
        # Atomic write
        temp_file = self.VAULT_FILE.with_suffix('.tmp')
        with open(temp_file, 'w') as f:
            f.write(encrypted)
        try:
            os.chmod(temp_file, 0o600)
            temp_file.rename(self.VAULT_FILE)
        except:
            temp_file.unlink(missing_ok=True)
            raise
    
    def _load_usage(self) -> List[KeyUsage]:
        """Load key usage history."""
        if not self.USAGE_FILE.exists():
            return []
        
        try:
            with open(self.USAGE_FILE, 'r') as f:
                data = yaml.safe_load(f)
            
            usage = []
            for item in data or []:
                usage.append(KeyUsage(
                    service=item.get('service', ''),
                    device_id=item.get('device_id', ''),
                    timestamp=item.get('timestamp', ''),
                    operation=item.get('operation', ''),
                    success=item.get('success', False),
                ))
            return usage
        except Exception:
            return []
    
    def _save_usage(self, usage: List[KeyUsage]):
        """Save key usage history."""
        data = []
        for item in usage:
            data.append({
                'service': item.service,
                'device_id': item.device_id,
                'timestamp': item.timestamp,
                'operation': item.operation,
                'success': item.success,
            })
        
        with open(self.USAGE_FILE, 'w') as f:
            yaml.dump(data, f)
        try:
            os.chmod(self.USAGE_FILE, 0o600)
        except:
            pass
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()
    
    # Public API
    
    def add_key(self, service: str, key: str, is_shared: bool = False,
                environment: str = "default", description: str = "") -> Dict:
        """
        Add a new API key to the vault.
        
        Args:
            service: Name of the service (e.g., 'groq', 'stripe')
            key: The API key value
            is_shared: If True, share with all devices
            environment: Environment name (prod, dev, test)
            description: Optional description
            
        Returns:
            dict: Result with status and key info
        """
        # Validate service name
        if not service or not service.isalnum():
            return {
                'status': 'error',
                'error': 'Invalid service name',
                'message': 'Service name must be alphanumeric',
            }
        
        # Validate key
        if not key or len(key) < 5:
            return {
                'status': 'error',
                'error': 'Invalid key',
                'message': 'Key must be at least 5 characters',
            }
        
        # Load current vault
        vault = self._load_vault()
        
        # Check if service already exists
        if service in vault:
            return {
                'status': 'error',
                'error': 'Service already exists',
                'message': f'Use "vibe sync keys remove {service}" first, or use a different service name',
            }
        
        # Get current device ID
        current_device = self.identity_manager.get_current_device()
        device_id = current_device.device_id if current_device else "unknown"
        
        # Create new key
        timestamp = self._get_timestamp()
        new_key = APIKey(
            service=service,
            key=key,
            is_shared=is_shared,
            environment=environment,
            description=description,
            created_at=timestamp,
            updated_at=timestamp,
            usage_count=0,
            last_used="",
            shared_with=[device_id] if is_shared else [],
        )
        
        vault[service] = new_key
        self._save_vault(vault)
        
        # Log usage
        self._log_usage(service, device_id, "add", True)
        
        return {
            'status': 'added',
            'service': service,
            'is_shared': is_shared,
            'environment': environment,
            'message': f'API key for "{service}" added successfully',
        }
    
    def remove_key(self, service: str) -> Dict:
        """
        Remove an API key from the vault.
        
        Args:
            service: Name of the service
            
        Returns:
            dict: Result with status
        """
        vault = self._load_vault()
        
        if service not in vault:
            return {
                'status': 'error',
                'error': 'Service not found',
                'message': f'No API key for "{service}" found',
            }
        
        del vault[service]
        self._save_vault(vault)
        
        # Get current device ID for logging
        current_device = self.identity_manager.get_current_device()
        device_id = current_device.device_id if current_device else "unknown"
        
        # Log usage
        self._log_usage(service, device_id, "remove", True)
        
        return {
            'status': 'removed',
            'service': service,
            'message': f'API key for "{service}" removed',
        }
    
    def get_key(self, service: str, device_id: Optional[str] = None) -> Optional[str]:
        """
        Get an API key for a service.
        
        Args:
            service: Name of the service
            device_id: Optional device ID to check access
            
        Returns:
            str or None: The API key if accessible, None otherwise
        """
        vault = self._load_vault()
        
        if service not in vault:
            return None
        
        key = vault[service]
        
        # Check if device has access
        if device_id:
            # If key is not shared, only the original device can access
            if not key.is_shared and device_id not in key.shared_with:
                return None
        
        # Log usage
        if device_id:
            self._log_usage(service, device_id, "get", True)
            
            # Update usage stats
            key.usage_count += 1
            key.last_used = self._get_timestamp()
            vault[service] = key
            self._save_vault(vault)
        
        return key.key
    
    def list_keys(self) -> List[Dict]:
        """
        List all API keys in the vault.
        
        Returns:
            list: List of key info dictionaries
        """
        vault = self._load_vault()
        current_device = self.identity_manager.get_current_device()
        current_device_id = current_device.device_id if current_device else None
        
        result = []
        for service, key in vault.items():
            # Check if this device can access the key
            accessible = True
            if current_device_id and not key.is_shared:
                if current_device_id not in key.shared_with:
                    accessible = False
            
            result.append({
                'service': service,
                'environment': key.environment,
                'description': key.description,
                'is_shared': key.is_shared,
                'shared_with_count': len(key.shared_with) if key.is_shared else 0,
                'usage_count': key.usage_count,
                'last_used': key.last_used,
                'created_at': key.created_at,
                'accessible': accessible,
            })
        
        return sorted(result, key=lambda x: x['service'])
    
    def update_key(self, service: str, is_shared: Optional[bool] = None,
                   environment: Optional[str] = None,
                   description: Optional[str] = None) -> Dict:
        """
        Update an API key's properties.
        
        Args:
            service: Name of the service
            is_shared: New shared status
            environment: New environment
            description: New description
            
        Returns:
            dict: Result with status
        """
        vault = self._load_vault()
        
        if service not in vault:
            return {
                'status': 'error',
                'error': 'Service not found',
            }
        
        key = vault[service]
        
        if is_shared is not None:
            key.is_shared = is_shared
        if environment is not None:
            key.environment = environment
        if description is not None:
            key.description = description
        
        key.updated_at = self._get_timestamp()
        vault[service] = key
        self._save_vault(vault)
        
        return {
            'status': 'updated',
            'service': service,
            'message': f'API key for "{service}" updated',
        }
    
    def share_key(self, service: str, device_ids: List[str]) -> Dict:
        """
        Share an API key with specific devices.
        
        Args:
            service: Name of the service
            device_ids: List of device IDs to share with
            
        Returns:
            dict: Result with status
        """
        vault = self._load_vault()
        
        if service not in vault:
            return {
                'status': 'error',
                'error': 'Service not found',
            }
        
        key = vault[service]
        
        # Only shared keys can be explicitly shared
        if not key.is_shared:
            return {
                'status': 'error',
                'error': 'Key is not shared',
                'message': 'First mark the key as shared with: vibe sync keys update <service> --shared true',
            }
        
        # Update shared_with list
        key.shared_with = list(set(key.shared_with + device_ids))
        key.updated_at = self._get_timestamp()
        vault[service] = key
        self._save_vault(vault)
        
        return {
            'status': 'shared',
            'service': service,
            'shared_with': device_ids,
            'message': f'API key for "{service}" shared with {len(device_ids)} device(s)',
        }
    
    def unshare_key(self, service: str, device_ids: List[str]) -> Dict:
        """
        Remove sharing of an API key with specific devices.
        
        Args:
            service: Name of the service
            device_ids: List of device IDs to remove from sharing
            
        Returns:
            dict: Result with status
        """
        vault = self._load_vault()
        
        if service not in vault:
            return {
                'status': 'error',
                'error': 'Service not found',
            }
        
        key = vault[service]
        
        # Remove device IDs from shared_with
        key.shared_with = [d for d in key.shared_with if d not in device_ids]
        key.updated_at = self._get_timestamp()
        vault[service] = key
        self._save_vault(vault)
        
        return {
            'status': 'unshared',
            'service': service,
            'removed_from': device_ids,
            'message': f'API key for "{service}" unshared from {len(device_ids)} device(s)',
        }
    
    def get_shared_keys(self) -> List[Dict]:
        """
        Get all shared API keys.
        
        Returns:
            list: List of shared key info
        """
        vault = self._load_vault()
        
        result = []
        for service, key in vault.items():
            if key.is_shared:
                result.append({
                    'service': service,
                    'environment': key.environment,
                    'shared_with_count': len(key.shared_with),
                    'usage_count': key.usage_count,
                })
        
        return sorted(result, key=lambda x: x['service'])
    
    def get_usage_stats(self, service: Optional[str] = None, 
                       period: str = "all") -> Dict:
        """
        Get usage statistics for API keys.
        
        Args:
            service: Optional service filter
            period: Time period ('all', 'day', 'week', 'month')
            
        Returns:
            dict: Usage statistics
        """
        usage = self._load_usage()
        vault = self._load_vault()
        
        stats = {
            'total_operations': 0,
            'successful': 0,
            'failed': 0,
            'by_service': {},
        }
        
        for item in usage:
            # Filter by service if specified
            if service and item.service != service:
                continue
            
            # Filter by period
            if period != "all":
                if not self._is_in_period(item.timestamp, period):
                    continue
            
            stats['total_operations'] += 1
            if item.success:
                stats['successful'] += 1
            else:
                stats['failed'] += 1
            
            # By service stats
            if item.service not in stats['by_service']:
                stats['by_service'][item.service] = {'success': 0, 'fail': 0}
            if item.success:
                stats['by_service'][item.service]['success'] += 1
            else:
                stats['by_service'][item.service]['fail'] += 1
        
        # Add key info
        stats['keys'] = {}
        for svc, key in vault.items():
            if service is None or svc == service:
                stats['keys'][svc] = {
                    'is_shared': key.is_shared,
                    'total_usage': key.usage_count,
                    'last_used': key.last_used,
                }
        
        return stats
    
    def _log_usage(self, service: str, device_id: str, operation: str, success: bool):
        """Log a key usage event."""
        usage = self._load_usage()
        
        new_usage = KeyUsage(
            service=service,
            device_id=device_id,
            timestamp=self._get_timestamp(),
            operation=operation,
            success=success,
        )
        
        usage.append(new_usage)
        
        # Keep only last 1000 entries
        if len(usage) > 1000:
            usage = usage[-1000:]
        
        self._save_usage(usage)
    
    def _is_in_period(self, timestamp: str, period: str) -> bool:
        """Check if a timestamp is within the specified period."""
        from datetime import datetime, timezone, timedelta
        
        if period == "all":
            return True
        
        try:
            ts = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            now = datetime.now(timezone.utc)
            
            if period == "day":
                return now - ts < timedelta(days=1)
            elif period == "week":
                return now - ts < timedelta(weeks=1)
            elif period == "month":
                return now - ts < timedelta(days=30)
            else:
                return True
        except:
            return True
    
    def export_keys(self, password: Optional[str] = None) -> Dict:
        """
        Export all keys as an encrypted backup.
        
        Args:
            password: Optional password for additional encryption
            
        Returns:
            dict: Export result with encrypted data
        """
        vault = self._load_vault()
        
        # Convert to serializable format
        data = {}
        for service, key in vault.items():
            data[service] = {
                'key': key.key,
                'is_shared': key.is_shared,
                'environment': key.environment,
                'description': key.description,
            }
        
        # Encrypt
        if password:
            # Use password-based encryption
            salt = os.urandom(16)
            derived_key = self._derive_key(password, salt)
            fernet = Fernet(derived_key)
            encrypted = fernet.encrypt(json.dumps(data).encode()).decode()
            
            return {
                'status': 'exported',
                'data': encrypted,
                'salt': base64.b64encode(salt).decode(),
                'algorithm': 'PBKDF2-HMAC-SHA256',
                'message': 'Keys exported with password encryption',
            }
        else:
            # Use standard encryption
            encrypted = self._encrypt(json.dumps(data))
            
            return {
                'status': 'exported',
                'data': encrypted,
                'message': 'Keys exported with standard encryption',
            }
    
    def import_keys(self, encrypted_data: str, password: Optional[str] = None) -> Dict:
        """
        Import keys from an encrypted backup.
        
        Args:
            encrypted_data: Encrypted data from export
            password: Optional password for decryption
            
        Returns:
            dict: Import result
        """
        try:
            if password:
                # This is a simplified implementation
                # In production, we'd need the salt and algorithm from export
                # For now, assume the data is encrypted with our key
                decrypted = self._decrypt(encrypted_data)
            else:
                decrypted = self._decrypt(encrypted_data)
            
            data = json.loads(decrypted)
            vault = self._load_vault()
            
            imported_count = 0
            for service, key_data in data.items():
                if service not in vault:
                    timestamp = self._get_timestamp()
                    vault[service] = APIKey(
                        service=service,
                        key=key_data['key'],
                        is_shared=key_data.get('is_shared', False),
                        environment=key_data.get('environment', 'default'),
                        description=key_data.get('description', ''),
                        created_at=timestamp,
                        updated_at=timestamp,
                    )
                    imported_count += 1
            
            self._save_vault(vault)
            
            return {
                'status': 'imported',
                'imported_count': imported_count,
                'message': f'Successfully imported {imported_count} key(s)',
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'message': 'Failed to import keys',
            }


# Singleton instance
_key_vault = None


def get_key_vault():
    """Get the singleton KeyVault instance."""
    global _key_vault
    if _key_vault is None:
        _key_vault = KeyVault()
    return _key_vault


if __name__ == "__main__":
    # Test the key vault
    print("Testing Key Vault...")
    
    # Initialize identity first
    from .identity_manager import IdentityManager
    identity = IdentityManager()
    
    # If not initialized, init now
    if not identity.get_user_info():
        print("Please run: vibe sync init")
        print("Then run this test again.")
    else:
        vault = KeyVault()
        
        # Add a test key
        result = vault.add_key("test_service", "test_key_12345", is_shared=True)
        print(f"Add key: {result}")
        
        # List keys
        keys = vault.list_keys()
        print(f"Keys: {keys}")
        
        # Get a key
        key = vault.get_key("test_service")
        print(f"Retrieved key: {'***' + key[-4:] if key else None}")
        
        # Clean up
        vault.remove_key("test_service")
        print("Test key removed")
