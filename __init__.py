"""
Vibe Sync - Multi-Device Workspace Synchronization

This module provides cross-device synchronization for Vibe CLI.
Enable it with: vibe skill enable vibe-sync
"""

from .sync_core import SyncEngine, SyncCLI
from .identity_manager import IdentityManager
from .key_vault import KeyVault
from . import devices

__version__ = "0.1.0"
__author__ = "BleakNarratives / Mistral AI"

# Main entry point for Vibe skill system
def register_skill(cli):
    """Register vibe-sync commands with Vibe CLI."""
    sync_cli = SyncCLI()
    
    # Register main command group
    @cli.group()
    def sync():
        """Multi-device workspace synchronization."""
        pass
    
    # Device commands
    sync.add_command(sync_cli.devices_list, 'devices list')
    sync.add_command(sync_cli.devices_show, 'devices show')
    sync.add_command(sync_cli.devices_remove, 'devices remove')
    sync.add_command(sync_cli.devices_rename, 'devices rename')
    sync.add_command(sync_cli.device_init, 'init')
    sync.add_command(sync_cli.device_associate, 'associate')
    
    # Key commands
    sync.add_command(sync_cli.keys_list, 'keys list')
    sync.add_command(sync_cli.keys_add, 'keys add')
    sync.add_command(sync_cli.keys_remove, 'keys remove')
    sync.add_command(sync_cli.keys_usage, 'keys usage')
    
    # Sync commands
    sync.add_command(sync_cli.sync_now, 'now')
    sync.add_command(sync_cli.sync_start, 'start')
    sync.add_command(sync_cli.sync_stop, 'stop')
    sync.add_command(sync_cli.sync_status, 'status')
    sync.add_command(sync_cli.sync_logs, 'logs')
    sync.add_command(sync_cli.sync_health, 'health')
    
    # Workspace commands
    sync.add_command(sync_cli.workspace_push, 'workspace push')
    sync.add_command(sync_cli.workspace_pull, 'workspace pull')
    sync.add_command(sync_cli.project_push, 'project push')
    sync.add_command(sync_cli.project_pull, 'project pull')
    
    # Config commands
    sync.add_command(sync_cli.config_show, 'config show')
    sync.add_command(sync_cli.config_set, 'config set')
    
    # Token commands
    sync.add_command(sync_cli.token_generate, 'token generate')
    sync.add_command(sync_cli.token_revoke, 'token revoke')
    
    # Run commands (for task orchestration)
    @cli.command()
    @click.argument('script')
    @click.option('--on', 'device_id', help='Run on specific device')
    @click.option('--best', is_flag=True, help='Run on best available device')
    @click.option('--wait', is_flag=True, help='Wait for completion')
    def run(script, device_id, best, wait):
        """Run a script on a remote device."""
        engine = SyncEngine()
        engine.run_task(script, device_id, best, wait)


def get_skill_info():
    """Return skill metadata for Vibe registry."""
    return {
        "name": "vibe-sync",
        "version": __version__,
        "description": "Multi-device workspace synchronization for Vibe",
        "author": __author__,
        "tags": ["distributed", "sync", "multi-device", "productivity"],
        "requirements": ["pyyaml>=6.0", "cryptography>=41.0", "click>=8.1.0"],
        "permissions": ["filesystem:read", "filesystem:write", "network:access"],
    }
