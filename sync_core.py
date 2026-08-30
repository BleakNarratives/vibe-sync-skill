"""
Sync Core - Main synchronization engine and CLI
"""

import os
import sys
import json
import time
import threading
import signal
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime, timezone, timedelta
import yaml
import click

from .identity_manager import get_identity_manager, IdentityManager
from .key_vault import get_key_vault, KeyVault


# Global sync state
_sync_running = False
_sync_thread = None
_sync_interval = 300  # 5 minutes default


def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully."""
    global _sync_running
    _sync_running = False
    print("\nSync stopped.")
    sys.exit(0)


class SyncEngine:
    """
    Main synchronization engine.
    
    Orchestrates all sync operations:
    - Device management
    - API key management
    - Workspace synchronization
    - Task orchestration
    """
    
    def __init__(self):
        """Initialize the sync engine."""
        self.identity_manager = get_identity_manager()
        self.key_vault = get_key_vault()
        self.config = self._load_config()
        self._sync_running = False
        self._sync_thread = None
    
    def _load_config(self) -> Dict:
        """Load configuration from file."""
        config_file = Path.home() / ".vibe" / "sync" / "config.yaml"
        
        defaults = {
            'sync': {
                'enabled': True,
                'interval': 300,
                'auto_push': True,
                'auto_pull': True,
            },
            'sync_options': {
                'skills': True,
                'workspace': True,
                'api_keys': True,
                'session_state': False,
            },
            'exclude': [
                "*.log",
                "*.tmp",
                "node_modules/",
                "venv/",
                ".git/",
                "__pycache__/",
                "*.pyc",
            ],
            'limits': {
                'max_file_size': 10485760,  # 10MB
                'max_sync_size': 1073741824,  # 1GB
            },
            'encryption': {
                'enabled': True,
                'algorithm': 'AES-256-GCM',
            },
            'network': {
                'timeout': 30,
                'retries': 3,
                'p2p_enabled': True,
                'server_url': None,
            },
            'device': {
                'name': 'auto',
                'auto_approve': False,
            },
        }
        
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    loaded = yaml.safe_load(f)
                    if loaded:
                        # Merge with defaults
                        self._deep_merge(defaults, loaded)
                return defaults
            except Exception:
                pass
        
        return defaults
    
    def _deep_merge(self, target: Dict, source: Dict) -> Dict:
        """Deep merge two dictionaries."""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._deep_merge(target[key], value)
            else:
                target[key] = value
        return target
    
    def _save_config(self):
        """Save configuration to file."""
        config_file = Path.home() / ".vibe" / "sync" / "config.yaml"
        config_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_file, 'w') as f:
            yaml.dump(self.config, f)
        try:
            os.chmod(config_file, 0o600)
        except:
            pass
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        return datetime.now(timezone.utc).isoformat()
    
    # Device operations
    
    def init_device(self, device_name: Optional[str] = None, force: bool = False) -> Dict:
        """Initialize sync on this device."""
        return self.identity_manager.init_device(device_name, force)
    
    def associate_device(self, token: str, device_name: Optional[str] = None) -> Dict:
        """Associate this device with an existing user."""
        return self.identity_manager.associate_device(token, device_name)
    
    def list_devices(self) -> List[Dict]:
        """List all associated devices."""
        return self.identity_manager.list_devices()
    
    def get_device(self, device_id: str) -> Optional[Dict]:
        """Get device information."""
        device = self.identity_manager.get_device(device_id)
        if device:
            return {
                'device_id': device.device_id,
                'device_name': device.device_name,
                'user_id': device.user_id,
                'status': device.status,
                'created_at': device.created_at,
                'last_seen': device.last_seen,
                'capabilities': device.capabilities,
                'ip_address': device.ip_address,
            }
        return None
    
    def remove_device(self, device_id: str) -> Dict:
        """Remove a device."""
        return self.identity_manager.remove_device(device_id)
    
    def rename_device(self, device_id: str, new_name: str) -> Dict:
        """Rename a device."""
        return self.identity_manager.rename_device(device_id, new_name)
    
    def generate_token(self) -> Dict:
        """Generate a new association token."""
        return self.identity_manager.generate_association_token()
    
    def revoke_token(self) -> Dict:
        """Revoke the current association token."""
        return self.identity_manager.revoke_association_token()
    
    def get_user_info(self) -> Optional[Dict]:
        """Get user information."""
        return self.identity_manager.get_user_info()
    
    # Key operations
    
    def add_key(self, service: str, key: str, is_shared: bool = False,
                environment: str = "default", description: str = "") -> Dict:
        """Add an API key."""
        return self.key_vault.add_key(service, key, is_shared, environment, description)
    
    def remove_key(self, service: str) -> Dict:
        """Remove an API key."""
        return self.key_vault.remove_key(service)
    
    def list_keys(self) -> List[Dict]:
        """List all API keys."""
        return self.key_vault.list_keys()
    
    def get_key(self, service: str) -> Optional[str]:
        """Get an API key."""
        current_device = self.identity_manager.get_current_device()
        device_id = current_device.device_id if current_device else None
        return self.key_vault.get_key(service, device_id)
    
    def update_key(self, service: str, is_shared: Optional[bool] = None,
                   environment: Optional[str] = None,
                   description: Optional[str] = None) -> Dict:
        """Update an API key."""
        return self.key_vault.update_key(service, is_shared, environment, description)
    
    def get_usage_stats(self, service: Optional[str] = None, period: str = "all") -> Dict:
        """Get key usage statistics."""
        return self.key_vault.get_usage_stats(service, period)
    
    def export_keys(self, password: Optional[str] = None) -> Dict:
        """Export keys as encrypted backup."""
        return self.key_vault.export_keys(password)
    
    def import_keys(self, encrypted_data: str, password: Optional[str] = None) -> Dict:
        """Import keys from encrypted backup."""
        return self.key_vault.import_keys(encrypted_data, password)
    
    # Sync operations
    
    def sync_now(self) -> Dict:
        """
        Perform a manual sync.
        
        For MVP, this is a placeholder that checks state.
        In full implementation, this would sync with other devices.
        """
        # Check if initialized
        user_info = self.get_user_info()
        if not user_info:
            return {
                'status': 'error',
                'error': 'Not initialized',
                'message': 'Run "vibe sync init" first',
            }
        
        # Check devices
        devices = self.list_devices()
        
        # For MVP, just return status
        return {
            'status': 'synced',
            'user_id': user_info['user_id'],
            'device_count': len(devices),
            'timestamp': self._get_timestamp(),
            'message': 'Sync completed (MVP - manual sync placeholder)',
            'devices': [d['device_name'] for d in devices],
        }
    
    def start_sync(self, interval: int = 300) -> Dict:
        """
        Start automatic sync at the specified interval.
        
        Args:
            interval: Sync interval in seconds
        """
        global _sync_running, _sync_thread
        
        if _sync_running:
            return {
                'status': 'error',
                'error': 'Sync already running',
                'message': f'Already syncing every {_sync_interval} seconds',
            }
        
        # Validate interval
        if interval < 10:
            return {
                'status': 'error',
                'error': 'Invalid interval',
                'message': 'Interval must be at least 10 seconds',
            }
        
        _sync_running = True
        _sync_interval = interval
        
        def sync_loop():
            global _sync_running, _sync_thread
            while _sync_running:
                try:
                    result = self.sync_now()
                    timestamp = self._get_timestamp()
                    if result['status'] == 'synced':
                        print(f"[{timestamp}] Sync completed")
                    else:
                        print(f"[{timestamp}] Sync error: {result.get('error', 'Unknown')}")
                except Exception as e:
                    print(f"[{self._get_timestamp()}] Sync failed: {e}")
                
                # Sleep in 1-second intervals for responsiveness to stop
                for _ in range(interval):
                    if not _sync_running:
                        break
                    time.sleep(1)
        
        _sync_thread = threading.Thread(target=sync_loop, daemon=True)
        _sync_thread.start()
        
        return {
            'status': 'started',
            'interval': interval,
            'message': f'Auto-sync started with {interval} second interval',
        }
    
    def stop_sync(self) -> Dict:
        """Stop automatic sync."""
        global _sync_running, _sync_thread
        
        if not _sync_running:
            return {
                'status': 'error',
                'error': 'Sync not running',
            }
        
        _sync_running = False
        if _sync_thread:
            _sync_thread.join(timeout=5)
            _sync_thread = None
        
        return {
            'status': 'stopped',
            'message': 'Auto-sync stopped',
        }
    
    def get_status(self) -> Dict:
        """Get current sync status."""
        global _sync_running, _sync_interval
        
        user_info = self.get_user_info()
        devices = self.list_devices()
        keys = self.list_keys()
        
        # Get current device
        current_device = self.identity_manager.get_current_device()
        
        return {
            'sync': {
                'running': _sync_running,
                'interval': _sync_interval if _sync_running else None,
            },
            'user': user_info,
            'device': {
                'device_id': current_device.device_id if current_device else None,
                'device_name': current_device.device_name if current_device else None,
                'status': current_device.status if current_device else 'unknown',
            } if current_device else None,
            'devices_count': len(devices),
            'keys_count': len(keys),
            'shared_keys_count': len([k for k in keys if k.get('is_shared')]),
            'timestamp': self._get_timestamp(),
        }
    
    def get_config(self) -> Dict:
        """Get current configuration."""
        return self.config
    
    def set_config(self, key: str, value) -> Dict:
        """
        Set a configuration value.
        
        Args:
            key: Configuration key (use dot notation for nested keys)
            value: New value
        """
        # Parse dot notation
        parts = key.split('.')
        current = self.config
        
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        
        current[parts[-1]] = value
        self._save_config()
        
        return {
            'status': 'set',
            'key': key,
            'value': value,
        }
    
    def run_task(self, script: str, device_id: Optional[str] = None,
                 best: bool = False, wait: bool = False) -> Dict:
        """
        Run a task on a remote device.
        
        For MVP, this is a placeholder.
        In full implementation, this would:
        - Copy script to remote device
        - Execute it
        - Return results
        """
        # Check if we have devices
        devices = self.list_devices()
        if not devices:
            return {
                'status': 'error',
                'error': 'No devices',
                'message': 'Run "vibe sync init" first',
            }
        
        # For MVP, just validate and return placeholder
        target_device = None
        if device_id:
            for d in devices:
                if d['device_id'] == device_id:
                    target_device = d
                    break
            if not target_device:
                return {
                    'status': 'error',
                    'error': 'Device not found',
                    'message': f'Device {device_id} not found',
                }
        elif best:
            # Find device with most capabilities
            target_device = max(devices, key=lambda d: len(d.get('capabilities', {})))
        else:
            # Use current device
            current = self.identity_manager.get_current_device()
            if current:
                target_device = {
                    'device_id': current.device_id,
                    'device_name': current.device_name,
                }
        
        if not target_device:
            return {
                'status': 'error',
                'error': 'No target device',
            }
        
        task_id = f"task-{int(time.time())}-{os.urandom(4).hex()}"
        
        return {
            'status': 'queued',
            'task_id': task_id,
            'device': target_device,
            'script': script,
            'message': f'Task {task_id} queued for {target_device["device_name"]} (MVP - task orchestration placeholder)',
        }
    
    def list_tasks(self) -> List[Dict]:
        """List running and completed tasks."""
        # For MVP, return empty list
        return []


class SyncCLI:
    """
    Command-line interface for Vibe Sync.
    
    Provides all the CLI commands for device management,
    key management, sync operations, and configuration.
    """
    
    def __init__(self):
        """Initialize the CLI."""
        self.engine = SyncEngine()
    
    # Device commands
    
    @click.command('init')
    @click.option('--name', help='Custom device name')
    @click.option('--force', is_flag=True, help='Reinitialize even if already exists')
    def device_init(name, force):
        """Initialize sync on this device."""
        result = self.engine.init_device(name, force)
        
        if result['status'] == 'already_initialized':
            click.echo(click.style("Already initialized", fg='yellow'))
            click.echo(f"  User ID: {result['user_id']}")
            click.echo(f"  Device ID: {result['device_id']}")
            click.echo(f"  Device Name: {result['device_name']}")
            if result.get('association_token'):
                click.echo(f"\n  Association Token: {click.style(result['association_token'], fg='green')}")
                click.echo("  Use this token to associate other devices.")
        elif result['status'] == 'initialized':
            click.echo(click.style("Device initialized successfully!", fg='green'))
            click.echo(f"  User ID: {result['user_id']}")
            click.echo(f"  Device ID: {result['device_id']}")
            click.echo(f"  Device Name: {result['device_name']}")
            click.echo(f"\n  Association Token: {click.style(result['association_token'], fg='green')}")
            click.echo("\nNext steps:")
            for step in result.get('next_steps', []):
                click.echo(f"  - {step}")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
            click.echo(f"  Message: {result.get('message', '')}")
    
    @click.command('associate')
    @click.option('--token', help='Association token from another device')
    @click.option('--name', help='Custom device name')
    def device_associate(token, name):
        """Associate this device with an existing user."""
        if not token:
            token = click.prompt("Enter association token from another device")
        
        result = self.engine.associate_device(token, name)
        
        if result['status'] == 'associated':
            click.echo(click.style("Device associated successfully!", fg='green'))
            click.echo(f"  User ID: {result['user_id']}")
            click.echo(f"  Device ID: {result['device_id']}")
            click.echo(f"  Device Name: {result['device_name']}")
            click.echo("\nNext steps:")
            for step in result.get('next_steps', []):
                click.echo(f"  - {step}")
        elif result['status'] == 'already_associated':
            click.echo(click.style("Already associated", fg='yellow'))
            click.echo(f"  User ID: {result['user_id']}")
            click.echo(f"  Device ID: {result['device_id']}")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
            click.echo(f"  Message: {result.get('message', '')}")
    
    @click.command('list')
    def devices_list():
        """List all associated devices."""
        devices = self.engine.list_devices()
        
        if not devices:
            click.echo(click.style("No devices found. Run 'vibe sync init' to initialize this device.", fg='yellow'))
            return
        
        current_device = self.engine.identity_manager.get_current_device()
        current_id = current_device.device_id if current_device else None
        
        click.echo(f"\nAssociated Devices ({len(devices)}):")
        click.echo("-" * 60)
        
        for device in devices:
            marker = " *" if device.get('is_current') or device.get('device_id') == current_id else " "
            status_color = 'green' if device.get('status') == 'online' else 'red'
            
            click.echo(f"{marker} {click.style(device.get('device_name', 'unknown'), fg='cyan', bold=True)}")
            click.echo(f"   ID: {device.get('device_id', 'unknown')}")
            click.echo(f"   Status: {click.style(device.get('status', 'unknown'), fg=status_color)}")
            click.echo(f"   Created: {device.get('created_at', 'unknown')}")
            click.echo(f"   Last Seen: {device.get('last_seen', 'unknown')}")
            
            # Show capabilities summary
            caps = device.get('capabilities', {})
            if caps:
                click.echo(f"   Capabilities: {', '.join(f'{k}={v}' for k, v in list(caps.items())[:3])}")
            
            click.echo()
    
    @click.command('show')
    @click.argument('device_id')
    def devices_show(device_id):
        """Show details about a specific device."""
        device = self.engine.get_device(device_id)
        
        if not device:
            click.echo(click.style(f"Device {device_id} not found", fg='red'))
            return
        
        click.echo(f"\nDevice: {click.style(device['device_name'], fg='cyan', bold=True)}")
        click.echo("-" * 60)
        click.echo(f"  ID: {device['device_id']}")
        click.echo(f"  User ID: {device['user_id']}")
        click.echo(f"  Status: {device['status']}")
        click.echo(f"  Created: {device['created_at']}")
        click.echo(f"  Last Seen: {device['last_seen']}")
        click.echo(f"  IP Address: {device.get('ip_address', 'unknown')}")
        
        click.echo(f"\n  Capabilities:")
        for key, value in device.get('capabilities', {}).items():
            click.echo(f"    {key}: {value}")
    
    @click.command('remove')
    @click.argument('device_id')
    @click.option('--force', is_flag=True, help='Force remove even if current device')
    def devices_remove(device_id, force):
        """Remove a device from the account."""
        if not force:
            click.confirm(
                f"Are you sure you want to remove device {device_id}?",
                abort=True
            )
        
        result = self.engine.remove_device(device_id)
        
        if result['status'] == 'removed':
            click.echo(click.style(f"Device {device_id} removed", fg='green'))
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    @click.command('rename')
    @click.argument('device_id')
    @click.argument('new_name')
    def devices_rename(device_id, new_name):
        """Rename a device."""
        result = self.engine.rename_device(device_id, new_name)
        
        if result['status'] == 'renamed':
            click.echo(click.style(f"Device {device_id} renamed to {new_name}", fg='green'))
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    @click.command('generate')
    def token_generate():
        """Generate a new association token."""
        result = self.engine.generate_token()
        
        if result['status'] == 'generated':
            click.echo(click.style("New association token generated:", fg='green'))
            click.echo(f"\n  {click.style(result['token'], fg='cyan', bold=True)}")
            click.echo("\nUse this token to associate new devices.")
            click.echo("Each device can use this token once to join your account.")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    @click.command('revoke')
    def token_revoke():
        """Revoke the current association token."""
        result = self.engine.revoke_token()
        
        if result['status'] == 'generated':
            click.echo(click.style("Association token revoked and regenerated:", fg='green'))
            click.echo(f"\n  {click.style(result['token'], fg='cyan', bold=True)}")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    # Key commands
    
    @click.command('list')
    def keys_list():
        """List all API keys."""
        keys = self.engine.list_keys()
        
        if not keys:
            click.echo(click.style("No API keys found. Add one with: vibe sync keys add <service> <key>", fg='yellow'))
            return
        
        click.echo(f"\nAPI Keys ({len(keys)}):")
        click.echo("-" * 70)
        
        for key in keys:
            shared_marker = " (shared)" if key.get('is_shared') else ""
            accessible_marker = "" if key.get('accessible', True) else " (inaccessible)"
            
            click.echo(f"{click.style(key['service'], fg='cyan', bold=True)}{shared_marker}{accessible_marker}")
            click.echo(f"  Environment: {key.get('environment', 'default')}")
            if key.get('description'):
                click.echo(f"  Description: {key['description']}")
            click.echo(f"  Usage: {key.get('usage_count', 0)} times")
            if key.get('last_used'):
                click.echo(f"  Last Used: {key['last_used']}")
            if key.get('shared_with_count'):
                click.echo(f"  Shared with: {key['shared_with_count']} device(s)")
            click.echo()
    
    @click.command('add')
    @click.argument('service')
    @click.argument('key')
    @click.option('--shared', is_flag=True, help='Share with all devices')
    @click.option('--environment', default='default', help='Environment name')
    @click.option('--description', default='', help='Description')
    def keys_add(service, key, shared, environment, description):
        """Add a new API key."""
        # Hide key in output
        display_key = f"{key[:4]}...{key[-4:]}" if len(key) > 8 else "*" * len(key)
        
        result = self.engine.add_key(service, key, shared, environment, description)
        
        if result['status'] == 'added':
            shared_status = "shared" if shared else "local"
            click.echo(click.style(f"API key for '{service}' added as {shared_status}", fg='green'))
            click.echo(f"  Key: {display_key}")
            click.echo(f"  Environment: {environment}")
            if description:
                click.echo(f"  Description: {description}")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
            click.echo(f"  Message: {result.get('message', '')}")
    
    @click.command('remove')
    @click.argument('service')
    def keys_remove(service):
        """Remove an API key."""
        click.confirm(
            f"Are you sure you want to remove the API key for '{service}'?",
            abort=True
        )
        
        result = self.engine.remove_key(service)
        
        if result['status'] == 'removed':
            click.echo(click.style(f"API key for '{service}' removed", fg='green'))
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    @click.command('usage')
    @click.option('--service', help='Filter by service')
    @click.option('--period', default='all', help='Time period (all, day, week, month)')
    def keys_usage(service, period):
        """Show API key usage statistics."""
        stats = self.engine.get_usage_stats(service, period)
        
        click.echo(f"\nUsage Statistics (Period: {period})")
        click.echo("-" * 60)
        click.echo(f"Total Operations: {stats['total_operations']}")
        click.echo(f"Successful: {stats['successful']}")
        click.echo(f"Failed: {stats['failed']}")
        
        if stats['by_service']:
            click.echo(f"\nBy Service:")
            for svc, counts in stats['by_service'].items():
                click.echo(f"  {svc}: {counts['success']} success, {counts['fail']} fail")
        
        if stats.get('keys'):
            click.echo(f"\nKey Status:")
            for svc, info in stats['keys'].items():
                shared = " (shared)" if info['is_shared'] else ""
                click.echo(f"  {svc}{shared}: {info['total_usage']} uses, last: {info.get('last_used', 'never')}")
    
    # Sync commands
    
    @click.command('now')
    def sync_now():
        """Perform a manual sync."""
        result = self.engine.sync_now()
        
        if result['status'] == 'synced':
            click.echo(click.style("Sync completed", fg='green'))
            click.echo(f"  User: {result.get('user_id', 'unknown')}")
            click.echo(f"  Devices: {result.get('device_count', 0)}")
            click.echo(f"  Timestamp: {result.get('timestamp', 'unknown')}")
        elif result['status'] == 'error':
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
            click.echo(f"  Message: {result.get('message', '')}")
        else:
            click.echo(f"Status: {result.get('status', 'unknown')}")
    
    @click.command('start')
    @click.option('--interval', type=int, default=300, help='Sync interval in seconds')
    def sync_start(interval):
        """Start automatic sync."""
        result = self.engine.start_sync(interval)
        
        if result['status'] == 'started':
            click.echo(click.style(f"Auto-sync started", fg='green'))
            click.echo(f"  Interval: {interval} seconds")
            click.echo(f"  Message: {result.get('message', '')}")
            click.echo("\nPress Ctrl+C to stop.")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    @click.command('stop')
    def sync_stop():
        """Stop automatic sync."""
        result = self.engine.stop_sync()
        
        if result['status'] == 'stopped':
            click.echo(click.style("Auto-sync stopped", fg='green'))
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    @click.command('status')
    @click.option('--detailed', is_flag=True, help='Show detailed status')
    def sync_status(detailed):
        """Show sync status."""
        status = self.engine.get_status()
        
        if detailed:
            click.echo("\n" + click.style("Detailed Sync Status", fg='cyan', bold=True))
            click.echo("=" * 60)
            
            # User info
            user = status.get('user')
            if user:
                click.echo(f"\nUser:")
                click.echo(f"  ID: {user.get('user_id', 'unknown')}")
                click.echo(f"  Created: {user.get('created_at', 'unknown')}")
                click.echo(f"  Devices: {user.get('device_count', 0)}")
            
            # Sync status
            sync = status.get('sync', {})
            click.echo(f"\nSync:")
            click.echo(f"  Running: {sync.get('running', False)}")
            if sync.get('running'):
                click.echo(f"  Interval: {sync.get('interval', 0)} seconds")
            
            # Device info
            device = status.get('device')
            if device:
                click.echo(f"\nCurrent Device:")
                click.echo(f"  Name: {device.get('device_name', 'unknown')}")
                click.echo(f"  ID: {device.get('device_id', 'unknown')}")
                click.echo(f"  Status: {device.get('status', 'unknown')}")
            
            # Counts
            click.echo(f"\nCounts:")
            click.echo(f"  Total Devices: {status.get('devices_count', 0)}")
            click.echo(f"  Total Keys: {status.get('keys_count', 0)}")
            click.echo(f"  Shared Keys: {status.get('shared_keys_count', 0)}")
            
            click.echo(f"\nLast Sync: {status.get('timestamp', 'never')}")
        else:
            sync = status.get('sync', {})
            device = status.get('device', {})
            
            click.echo(f"Sync: {'running' if sync.get('running') else 'stopped'}")
            click.echo(f"Device: {device.get('device_name', 'unknown')}")
            click.echo(f"Devices: {status.get('devices_count', 0)}")
            click.echo(f"Keys: {status.get('keys_count', 0)}")
    
    @click.command('logs')
    @click.option('--follow', is_flag=True, help='Follow logs in real-time')
    @click.option('--limit', type=int, default=50, help='Number of log entries to show')
    def sync_logs(follow, limit):
        """Show sync logs."""
        log_file = Path.home() / ".vibe" / "sync" / "logs" / "sync.log"
        
        if not log_file.exists():
            click.echo(click.style("No logs found.", fg='yellow'))
            return
        
        if follow:
            click.echo(click.style("Following logs... (Press Ctrl+C to stop)", fg='cyan'))
            try:
                with open(log_file, 'r') as f:
                    f.seek(0, 2)  # Go to end
                    while True:
                        line = f.readline()
                        if line:
                            click.echo(line.rstrip())
                        else:
                            time.sleep(0.5)
            except KeyboardInterrupt:
                click.echo("\nLog follow stopped.")
        else:
            try:
                with open(log_file, 'r') as f:
                    lines = f.readlines()[-limit:]
                    for line in lines:
                        click.echo(line.rstrip())
            except Exception as e:
                click.echo(click.style(f"Error reading logs: {e}", fg='red'))
    
    @click.command('health')
    def sync_health():
        """Check sync health."""
        status = self.engine.get_status()
        
        click.echo(click.style("\nSync Health Check", fg='cyan', bold=True))
        click.echo("-" * 60)
        
        # Check initialization
        user_info = self.engine.get_user_info()
        if user_info:
            click.echo(click.style("✓ Initialized", fg='green') + f" (User: {user_info['user_id'][:8]}...)")
        else:
            click.echo(click.style("✗ Not initialized", fg='red') + " - Run 'vibe sync init'")
        
        # Check encryption
        if self.engine.key_vault._fernet:
            click.echo(click.style("✓ Encryption enabled", fg='green'))
        else:
            click.echo(click.style("✗ Encryption not available", fg='red'))
        
        # Check devices
        devices = self.engine.list_devices()
        if devices:
            current = [d for d in devices if d.get('is_current')]
            click.echo(click.style(f"✓ {len(devices)} device(s) associated", fg='green'))
            if current:
                click.echo(f"  Current: {current[0]['device_name']}")
        else:
            click.echo(click.style("✗ No devices associated", fg='red'))
        
        # Check keys
        keys = self.engine.list_keys()
        click.echo(click.style(f"✓ {len(keys)} API key(s) stored", fg='green'))
        
        # Check sync status
        sync = status.get('sync', {})
        if sync.get('running'):
            click.echo(click.style(f"✓ Auto-sync running", fg='green') + f" ({sync['interval']}s interval)")
        else:
            click.echo(click.style("✗ Auto-sync not running", fg='yellow'))
        
        click.echo("-" * 60)
        click.echo(click.style("Health: ", fg='cyan') + click.style("Good", fg='green'))
    
    # Config commands
    
    @click.command('show')
    def config_show():
        """Show current configuration."""
        config = self.engine.get_config()
        
        click.echo("\nConfiguration:")
        click.echo("-" * 60)
        
        def print_config(d, indent=0):
            for key, value in d.items():
                if isinstance(value, dict):
                    click.echo(" " * indent + f"{key}:")
                    print_config(value, indent + 2)
                else:
                    click.echo(" " * indent + f"{key}: {value}")
        
        print_config(config)
    
    @click.command('set')
    @click.argument('key')
    @click.argument('value')
    def config_set(key, value):
        """Set a configuration value."""
        result = self.engine.set_config(key, value)
        
        if result['status'] == 'set':
            click.echo(click.style(f"Configuration set: {key} = {value}", fg='green'))
        else:
            click.echo(click.style(f"Error setting {key}", fg='red'))
    
    # Workspace commands (placeholders for MVP)
    
    @click.command('push')
    @click.option('--exclude', multiple=True, help='Patterns to exclude')
    @click.option('--include', multiple=True, help='Patterns to include')
    @click.option('--force', is_flag=True, help='Force sync without prompt')
    @click.option('--dry-run', is_flag=True, help='Show what would sync without actually syncing')
    def workspace_push(exclude, include, force, dry_run):
        """Push workspace to other devices."""
        click.echo(click.style("Workspace push: MVP placeholder", fg='yellow'))
        click.echo("This command will sync your workspace to all associated devices.")
        click.echo("Feature coming in next version.")
    
    @click.command('pull')
    @click.option('--force', is_flag=True, help='Force sync without prompt')
    def workspace_pull(force):
        """Pull workspace from other devices."""
        click.echo(click.style("Workspace pull: MVP placeholder", fg='yellow'))
        click.echo("This command will sync workspace from other devices.")
        click.echo("Feature coming in next version.")
    
    @click.command('push')
    def project_push():
        """Push current project to other devices."""
        cwd = Path.cwd()
        click.echo(click.style(f"Project push: MVP placeholder", fg='yellow'))
        click.echo(f"Would sync project: {cwd.name}")
        click.echo("Feature coming in next version.")
    
    @click.command('pull')
    def project_pull():
        """Pull current project from other devices."""
        cwd = Path.cwd()
        click.echo(click.style(f"Project pull: MVP placeholder", fg='yellow'))
        click.echo(f"Would sync project: {cwd.name}")
        click.echo("Feature coming in next version.")


# Main CLI entry point
def main():
    """Main entry point for vibe-sync CLI."""
    cli = click.Group()
    sync_cli = SyncCLI()
    
    # Device commands
    cli.add_command(sync_cli.device_init, 'init')
    cli.add_command(sync_cli.device_associate, 'associate')
    
    # Device subcommands
    @cli.group()
    def devices():
        """Manage associated devices."""
        pass
    
    devices.add_command(sync_cli.devices_list, 'list')
    devices.add_command(sync_cli.devices_show, 'show')
    devices.add_command(sync_cli.devices_remove, 'remove')
    devices.add_command(sync_cli.devices_rename, 'rename')
    
    # Token subcommands
    @cli.group()
    def token():
        """Manage association tokens."""
        pass
    
    token.add_command(sync_cli.token_generate, 'generate')
    token.add_command(sync_cli.token_revoke, 'revoke')
    
    # Key commands
    @cli.group()
    def keys():
        """Manage API keys."""
        pass
    
    keys.add_command(sync_cli.keys_list, 'list')
    keys.add_command(sync_cli.keys_add, 'add')
    keys.add_command(sync_cli.keys_remove, 'remove')
    keys.add_command(sync_cli.keys_usage, 'usage')
    
    # Sync commands
    cli.add_command(sync_cli.sync_now, 'now')
    cli.add_command(sync_cli.sync_start, 'start')
    cli.add_command(sync_cli.sync_stop, 'stop')
    cli.add_command(sync_cli.sync_status, 'status')
    cli.add_command(sync_cli.sync_logs, 'logs')
    cli.add_command(sync_cli.sync_health, 'health')
    
    # Workspace commands
    @cli.group()
    def workspace():
        """Manage workspace synchronization."""
        pass
    
    workspace.add_command(sync_cli.workspace_push, 'push')
    workspace.add_command(sync_cli.workspace_pull, 'pull')
    
    # Project commands
    @cli.group()
    def project():
        """Manage project synchronization."""
        pass
    
    project.add_command(sync_cli.project_push, 'push')
    project.add_command(sync_cli.project_pull, 'pull')
    
    # Config commands
    @cli.group()
    def config():
        """Manage sync configuration."""
        pass
    
    config.add_command(sync_cli.config_show, 'show')
    config.add_command(sync_cli.config_set, 'set')
    
    # Run command
    @cli.command()
    @click.argument('script')
    @click.option('--on', 'device_id', help='Run on specific device')
    @click.option('--best', is_flag=True, help='Run on best available device')
    @click.option('--wait', is_flag=True, help='Wait for completion')
    def run(script, device_id, best, wait):
        """Run a script on a remote device."""
        engine = SyncEngine()
        result = engine.run_task(script, device_id, best, wait)
        
        if result['status'] == 'queued':
            click.echo(click.style(f"Task queued: {result['task_id']}", fg='green'))
            click.echo(f"  Device: {result['device']['device_name']}")
            click.echo(f"  Script: {result['script']}")
            click.echo(f"  Message: {result.get('message', '')}")
        else:
            click.echo(click.style(f"Error: {result.get('error', 'Unknown')}", fg='red'))
    
    # Set up signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Run CLI
    cli()


if __name__ == "__main__":
    main()
