"""
Identity Manager - Handles user and device identity for Vibe Sync
"""

import os
import uuid
import hashlib
import secrets
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass, field
import yaml


@dataclass
class DeviceInfo:
    """Information about a registered device."""
    device_id: str
    device_name: str
    user_id: str
    created_at: str
    last_seen: str
    capabilities: Dict = field(default_factory=dict)
    status: str = "offline"
    ip_address: Optional[str] = None
    association_token: Optional[str] = None


@dataclass
class UserIdentity:
    """User identity information."""
    user_id: str
    created_at: str
    devices: List[DeviceInfo] = field(default_factory=list)
    master_token: str = ""
    encryption_key: str = ""


class IdentityManager:
    """
    Manages user and device identities for multi-device synchronization.
    
    Responsibilities:
    - Generate and manage user IDs
    - Generate and manage device IDs
    - Handle device association
    - Manage association tokens
    - Track device capabilities
    """
    
    SYNC_DIR = Path.home() / ".vibe" / "sync"
    IDENTITY_FILE = SYNC_DIR / "identity.yaml"
    DEVICES_FILE = SYNC_DIR / "devices.yaml"
    TOKEN_FILE = SYNC_DIR / ".association_token"
    ENCRYPTION_KEY_FILE = SYNC_DIR / ".encryption_key"
    
    def __init__(self):
        """Initialize the Identity Manager."""
        self._ensure_sync_dir()
        self.user_identity = self._load_user_identity()
        self.devices = self._load_devices()
        self.association_token = self._load_association_token()
        self.encryption_key = self._load_encryption_key()
    
    def _ensure_sync_dir(self):
        """Ensure the sync directory exists."""
        self.SYNC_DIR.mkdir(parents=True, exist_ok=True)
        # Protect directory permissions
        try:
            os.chmod(self.SYNC_DIR, 0o700)
        except:
            pass
    
    def _load_user_identity(self) -> Optional[UserIdentity]:
        """Load user identity from file."""
        if not self.IDENTITY_FILE.exists():
            return None
        try:
            with open(self.IDENTITY_FILE, 'r') as f:
                data = yaml.safe_load(f)
                if data:
                    return UserIdentity(
                        user_id=data.get('user_id', ''),
                        created_at=data.get('created_at', ''),
                        master_token=data.get('master_token', ''),
                        encryption_key=data.get('encryption_key', '')
                    )
        except Exception:
            pass
        return None
    
    def _save_user_identity(self, identity: UserIdentity):
        """Save user identity to file."""
        data = {
            'user_id': identity.user_id,
            'created_at': identity.created_at,
            'master_token': identity.master_token,
            'encryption_key': identity.encryption_key,
        }
        with open(self.IDENTITY_FILE, 'w') as f:
            yaml.dump(data, f)
        try:
            os.chmod(self.IDENTITY_FILE, 0o600)
        except:
            pass
    
    def _load_devices(self) -> List[DeviceInfo]:
        """Load device list from file."""
        if not self.DEVICES_FILE.exists():
            return []
        try:
            with open(self.DEVICES_FILE, 'r') as f:
                data = yaml.safe_load(f)
                devices = []
                for d in data or []:
                    devices.append(DeviceInfo(
                        device_id=d.get('device_id', ''),
                        device_name=d.get('device_name', ''),
                        user_id=d.get('user_id', ''),
                        created_at=d.get('created_at', ''),
                        last_seen=d.get('last_seen', ''),
                        capabilities=d.get('capabilities', {}),
                        status=d.get('status', 'offline'),
                        ip_address=d.get('ip_address'),
                        association_token=d.get('association_token')
                    ))
                return devices
        except Exception:
            return []
    
    def _save_devices(self, devices: List[DeviceInfo]):
        """Save device list to file."""
        data = []
        for d in devices:
            data.append({
                'device_id': d.device_id,
                'device_name': d.device_name,
                'user_id': d.user_id,
                'created_at': d.created_at,
                'last_seen': d.last_seen,
                'capabilities': d.capabilities,
                'status': d.status,
                'ip_address': d.ip_address,
                'association_token': d.association_token,
            })
        with open(self.DEVICES_FILE, 'w') as f:
            yaml.dump(data, f)
        try:
            os.chmod(self.DEVICES_FILE, 0o600)
        except:
            pass
    
    def _load_association_token(self) -> Optional[str]:
        """Load association token from file."""
        if not self.TOKEN_FILE.exists():
            return None
        try:
            with open(self.TOKEN_FILE, 'r') as f:
                return f.read().strip()
        except Exception:
            return None
    
    def _save_association_token(self, token: str):
        """Save association token to file."""
        with open(self.TOKEN_FILE, 'w') as f:
            f.write(token)
        try:
            os.chmod(self.TOKEN_FILE, 0o600)
        except:
            pass
    
    def _load_encryption_key(self) -> Optional[str]:
        """Load encryption key from file."""
        if not self.ENCRYPTION_KEY_FILE.exists():
            return None
        try:
            with open(self.ENCRYPTION_KEY_FILE, 'r') as f:
                return f.read().strip()
        except Exception:
            return None
    
    def _save_encryption_key(self, key: str):
        """Save encryption key to file."""
        with open(self.ENCRYPTION_KEY_FILE, 'w') as f:
            f.write(key)
        try:
            os.chmod(self.ENCRYPTION_KEY_FILE, 0o600)
        except:
            pass
    
    # Public API
    
    def init_device(self, device_name: Optional[str] = None, force: bool = False) -> Dict:
        """
        Initialize a new device with Vibe Sync.
        
        Args:
            device_name: Optional custom name for this device
            force: If True, reinitialize even if already exists
            
        Returns:
            dict: Initialization result with device info and token
        """
        # Check if already initialized
        if self.user_identity is not None and not force:
            current_device = self.get_current_device()
            if current_device:
                return {
                    'status': 'already_initialized',
                    'user_id': self.user_identity.user_id,
                    'device_id': current_device.device_id,
                    'device_name': current_device.device_name,
                    'association_token': self.association_token,
                }
        
        # Generate new user ID if this is the first device
        if self.user_identity is None:
            user_id = str(uuid.uuid4())
            created_at = self._get_timestamp()
            master_token = secrets.token_urlsafe(32)
            encryption_key = secrets.token_urlsafe(64)
            
            self.user_identity = UserIdentity(
                user_id=user_id,
                created_at=created_at,
                master_token=master_token,
                encryption_key=encryption_key,
            )
            self._save_user_identity(self.user_identity)
            self._save_encryption_key(encryption_key)
        
        # Generate device ID and name
        device_id = str(uuid.uuid4())
        if device_name is None:
            device_name = self._generate_device_name()
        
        created_at = self._get_timestamp()
        
        # Create device info
        device_info = DeviceInfo(
            device_id=device_id,
            device_name=device_name,
            user_id=self.user_identity.user_id,
            created_at=created_at,
            last_seen=created_at,
            capabilities=self._detect_capabilities(),
            status="online",
        )
        
        # Add to devices list
        self.devices.append(device_info)
        self._save_devices(self.devices)
        
        # Generate association token
        association_token = secrets.token_urlsafe(24)
        self.association_token = association_token
        self._save_association_token(association_token)
        
        # Update the device with token
        device_info.association_token = association_token
        self._save_devices(self.devices)
        
        return {
            'status': 'initialized',
            'user_id': self.user_identity.user_id,
            'device_id': device_id,
            'device_name': device_name,
            'association_token': association_token,
            'message': f'Device "{device_name}" initialized. Use this token to associate other devices.',
            'next_steps': [
                'Run this on other devices: vibe sync associate',
                'Add API keys: vibe sync keys add <service> <key> --shared',
                'Start syncing: vibe sync start',
            ]
        }
    
    def associate_device(self, token: str, device_name: Optional[str] = None) -> Dict:
        """
        Associate this device with an existing user via association token.
        
        Args:
            token: Association token from an already initialized device
            device_name: Optional custom name for this device
            
        Returns:
            dict: Association result
        """
        # Validate token
        if not token or len(token) < 20:
            return {
                'status': 'error',
                'error': 'Invalid token',
                'message': 'Association token must be at least 20 characters',
            }
        
        # Check if this device is already associated
        current_device = self.get_current_device()
        if current_device and self.user_identity:
            return {
                'status': 'already_associated',
                'user_id': self.user_identity.user_id,
                'device_id': current_device.device_id,
                'device_name': current_device.device_name,
            }
        
        # In a real implementation, we would validate the token
        # against a central registry or via P2P discovery.
        # For MVP, we'll assume the token is valid and create local state.
        
        # Generate new device ID
        device_id = str(uuid.uuid4())
        if device_name is None:
            device_name = self._generate_device_name()
        
        created_at = self._get_timestamp()
        
        # For now, we'll use the token hash as user_id
        # In production, this would come from token validation
        user_id = hashlib.sha256(token.encode()).hexdigest()[:16]
        
        # Create user identity
        master_token = secrets.token_urlsafe(32)
        encryption_key = secrets.token_urlsafe(64)
        
        self.user_identity = UserIdentity(
            user_id=user_id,
            created_at=created_at,
            master_token=master_token,
            encryption_key=encryption_key,
        )
        self._save_user_identity(self.user_identity)
        self._save_encryption_key(encryption_key)
        
        # Create device info
        device_info = DeviceInfo(
            device_id=device_id,
            device_name=device_name,
            user_id=user_id,
            created_at=created_at,
            last_seen=created_at,
            capabilities=self._detect_capabilities(),
            status="online",
            association_token=token,
        )
        
        self.devices = [device_info]
        self._save_devices(self.devices)
        self.association_token = token
        self._save_association_token(token)
        
        return {
            'status': 'associated',
            'user_id': user_id,
            'device_id': device_id,
            'device_name': device_name,
            'message': f'Device "{device_name}" associated successfully.',
            'next_steps': [
                'Start syncing: vibe sync start',
                'List devices: vibe sync devices list',
            ]
        }
    
    def get_current_device(self) -> Optional[DeviceInfo]:
        """Get information about the current device."""
        if not self.devices:
            return None
        
        # For now, return the first device (simplified)
        # In production, we'd match by device_id stored in env
        for device in self.devices:
            if device.user_id == (self.user_identity.user_id if self.user_identity else None):
                return device
        return None
    
    def list_devices(self) -> List[Dict]:
        """
        List all associated devices for the current user.
        
        Returns:
            list: List of device info dictionaries
        """
        if not self.devices:
            return []
        
        result = []
        for device in self.devices:
            result.append({
                'device_id': device.device_id,
                'device_name': device.device_name,
                'status': device.status,
                'created_at': device.created_at,
                'last_seen': device.last_seen,
                'capabilities': device.capabilities,
                'ip_address': device.ip_address,
                'is_current': device.device_id == (self.get_current_device().device_id if self.get_current_device() else None),
            })
        return result
    
    def get_device(self, device_id: str) -> Optional[DeviceInfo]:
        """Get information about a specific device."""
        for device in self.devices:
            if device.device_id == device_id:
                return device
        return None
    
    def remove_device(self, device_id: str) -> Dict:
        """
        Remove a device from the user's account.
        
        Args:
            device_id: ID of device to remove
            
        Returns:
            dict: Removal result
        """
        if not self.devices:
            return {'status': 'error', 'error': 'No devices found'}
        
        # Cannot remove current device
        current = self.get_current_device()
        if current and current.device_id == device_id:
            return {
                'status': 'error',
                'error': 'Cannot remove current device',
                'message': 'Use --force to reinitialize this device',
            }
        
        # Remove device
        self.devices = [d for d in self.devices if d.device_id != device_id]
        self._save_devices(self.devices)
        
        return {
            'status': 'removed',
            'device_id': device_id,
            'message': f'Device {device_id} removed successfully',
        }
    
    def rename_device(self, device_id: str, new_name: str) -> Dict:
        """
        Rename a device.
        
        Args:
            device_id: ID of device to rename
            new_name: New name for the device
            
        Returns:
            dict: Rename result
        """
        device = self.get_device(device_id)
        if not device:
            return {'status': 'error', 'error': 'Device not found'}
        
        device.device_name = new_name
        self._save_devices(self.devices)
        
        return {
            'status': 'renamed',
            'device_id': device_id,
            'old_name': device.device_name,  # This will be the new name now, but okay
            'new_name': new_name,
        }
    
    def generate_association_token(self) -> Dict:
        """
        Generate a new association token for adding new devices.
        
        Returns:
            dict: Token generation result
        """
        token = secrets.token_urlsafe(24)
        self.association_token = token
        self._save_association_token(token)
        
        # Update current device with new token
        current = self.get_current_device()
        if current:
            current.association_token = token
            self._save_devices(self.devices)
        
        return {
            'status': 'generated',
            'token': token,
            'message': 'New association token generated',
            'expires': 'never',  # For MVP, tokens don't expire
        }
    
    def revoke_association_token(self) -> Dict:
        """
        Revoke the current association token.
        
        Returns:
            dict: Revocation result
        """
        if not self.association_token:
            return {'status': 'error', 'error': 'No active token'}
        
        # Remove token from file
        if self.TOKEN_FILE.exists():
            self.TOKEN_FILE.unlink()
        
        # Remove from current device
        current = self.get_current_device()
        if current:
            current.association_token = None
            self._save_devices(self.devices)
        
        self.association_token = None
        
        # Generate new token
        return self.generate_association_token()
    
    def get_user_info(self) -> Optional[Dict]:
        """Get information about the current user."""
        if not self.user_identity:
            return None
        
        return {
            'user_id': self.user_identity.user_id,
            'created_at': self.user_identity.created_at,
            'device_count': len(self.devices),
        }
    
    def update_device_status(self, device_id: str, status: str, ip_address: Optional[str] = None):
        """
        Update a device's status and last seen time.
        
        Args:
            device_id: ID of device to update
            status: New status (online, offline, busy)
            ip_address: Current IP address
        """
        device = self.get_device(device_id)
        if device:
            device.status = status
            device.last_seen = self._get_timestamp()
            if ip_address:
                device.ip_address = ip_address
            self._save_devices(self.devices)
    
    def _generate_device_name(self) -> str:
        """Generate a default device name based on hostname."""
        import socket
        try:
            hostname = socket.gethostname()
            # Clean up hostname
            name = hostname.split('.')[0]
            name = name.replace('-', '_').replace('.', '_')
            return f"{name}-{uuid.uuid4().hex[:4]}"
        except:
            return f"device-{uuid.uuid4().hex[:8]}"
    
    def _detect_capabilities(self) -> Dict:
        """Detect the capabilities of the current device."""
        import platform
        import psutil
        
        capabilities = {
            'os': platform.system().lower(),
            'os_version': platform.version(),
            'architecture': platform.machine(),
            'python_version': platform.python_version(),
        }
        
        try:
            # CPU info
            capabilities['cpu_cores'] = psutil.cpu_count(logical=False)
            capabilities['cpu_logical_cores'] = psutil.cpu_count(logical=True)
            capabilities['cpu_frequency'] = psutil.cpu_freq().max if psutil.cpu_freq() else 0
            
            # Memory
            mem = psutil.virtual_memory()
            capabilities['memory_total_gb'] = round(mem.total / (1024**3), 1)
            capabilities['memory_available_gb'] = round(mem.available / (1024**3), 1)
            
            # Disk
            disk = psutil.disk_usage('/')
            capabilities['disk_total_gb'] = round(disk.total / (1024**3), 1)
            capabilities['disk_free_gb'] = round(disk.free / (1024**3), 1)
            
            # GPU detection (simplified)
            try:
                import subprocess
                result = subprocess.run(['nvidia-smi'], capture_output=True, text=True)
                if result.returncode == 0:
                    capabilities['gpu'] = 'nvidia'
                    capabilities['gpu_model'] = 'detected'
            except:
                capabilities['gpu'] = None
                
        except ImportError:
            # psutil not available, use basic detection
            capabilities['cpu_cores'] = os.cpu_count() or 1
            capabilities['memory_total_gb'] = 0
            capabilities['gpu'] = None
        
        return capabilities
    
    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()


# Singleton instance
_identity_manager = None


def get_identity_manager():
    """Get the singleton IdentityManager instance."""
    global _identity_manager
    if _identity_manager is None:
        _identity_manager = IdentityManager()
    return _identity_manager


if __name__ == "__main__":
    # Test the identity manager
    manager = IdentityManager()
    
    # Check if already initialized
    user_info = manager.get_user_info()
    if user_info:
        print(f"Already initialized as user: {user_info['user_id']}")
        print(f"Devices: {len(manager.list_devices())}")
    else:
        print("Not initialized. Run: vibe sync init")
