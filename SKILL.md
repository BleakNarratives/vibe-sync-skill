# Vibe Sync Skill
*Multi-Device Workspace Synchronization*

---

## Metadata

```yaml
name: vibe-sync
version: 0.1.0
id: vibe-sync
namespace: com.vibe.distributed
```

## Identity

| Field | Value |
|-------|-------|
| **Author** | BleakNarratives / Mistral AI |
| **Maintainer** | Mistral AI Community |
| **License** | MIT |
| **Homepage** | https://github.com/vibe-community/vibe-sync |
| **Issues** | https://github.com/vibe-community/vibe-sync/issues |

## Description

**Vibe Sync** enables seamless multi-device development by synchronizing your Vibe workspace across all your devices. Share API keys, sync skills, coordinate distributed tasks, and resume sessions anywhere.

### Why You Need This

- **One Setup, Everywhere** - Install skills once, use on all devices
- **Smart Key Sharing** - Share API keys across devices with rate limit tracking
- **Seamless Workflow** - Start coding on your laptop, continue on desktop
- **Device Orchestration** - Run heavy tasks on powerful machines automatically
- **Session Resumption** - Never lose your work context when switching devices

## Features

### Core Sync
- ✅ **Device Identity** - Unique device IDs with unified user account
- ✅ **API Key Vault** - Shared and per-device key storage with encryption
- ✅ **Skill Synchronization** - Keep skills consistent across all devices
- ✅ **Workspace Sync** - Project files, configurations, and state

### Advanced
- 🟡 **Distributed Tasks** - Route tasks to best available device
- 🟡 **Session Resumption** - Continue exactly where you left off
- 🟡 **Conflict Resolution** - Smart merging of changes
- 🟡 **Rate Limit Tracking** - Prevent API key overuse across devices

### Security
- ✅ **End-to-End Encryption** - All data encrypted in transit and at rest
- ✅ **Explicit Sharing** - You control what gets shared
- ✅ **Device Approval** - Manual approval for new device association
- ✅ **Audit Logging** - Track all sync operations

## Requirements

### Python Packages
```
pyyaml>=6.0
cryptography>=41.0
requests>=2.31.0
click>=8.1.0
psutil>=5.9.0
```

### System
- Python 3.10+
- Any Unix-like system (Linux, macOS, WSL)
- Windows (experimental)

## Permissions

The skill requires the following permissions:

| Permission | Scope | Reason |
|------------|-------|--------|
| `filesystem:read` | `~/.vibe/` | Read sync configuration |
| `filesystem:write` | `~/.vibe/sync/` | Write sync data |
| `filesystem:write` | Project directories | Sync workspace files |
| `network:access` | All | Device discovery, cloud sync |
| `process:spawn` | Local | Device capability detection |
| `env:read` | Local | Detect environment |

## Installation

```bash
# Method 1: From Vibe skill registry (when available)
vibe skill search vibe-sync
vibe skill install vibe-sync
vibe skill enable vibe-sync

# Method 2: Manual installation
cd /home/bleaknarratives/The-Werkz/vibe-sync
vibe skill install .
vibe skill enable vibe-sync

# Method 3: Clone from repo (future)
git clone https://github.com/vibe-community/vibe-sync.git
cd vibe-sync
vibe skill install .
vibe skill enable vibe-sync
```

## Quick Start

### Step 1: Initialize Sync
```bash
vibe sync init
```

This will:
- Generate a unique `user_id` and `device_id`
- Create the sync directory at `~/.vibe/sync/`
- Generate encryption keys
- Display your association token

### Step 2: Associate Another Device

On your second device:
```bash
vibe sync init
vibe sync associate
# Enter the association token from your first device
```

Or generate a new token on first device:
```bash
vibe sync token generate
# Copy the token and use on second device
```

### Step 3: Add API Keys
```bash
# Add a shared key (accessible by all your devices)
vibe sync keys add groq gsk_xxxxxx --shared

# Add a local key (only on this device)
vibe sync keys add github ghp_xxxxxx --local

# List all keys
vibe sync keys list
```

### Step 4: Start Syncing
```bash
# Manual sync
vibe sync now

# Auto-sync every 5 minutes
vibe sync start --interval 5m

# Sync a specific project
cd ~/projects/my-app
vibe sync project push
```

## Commands

### Device Management

| Command | Description |
|---------|-------------|
| `vibe sync init` | Initialize sync on this device |
| `vibe sync associate` | Associate with existing user |
| `vibe sync devices list` | List all your devices |
| `vibe sync devices show <id>` | Show device details |
| `vibe sync devices remove <id>` | Remove a device |
| `vibe sync devices rename <id> <name>` | Rename a device |
| `vibe sync token generate` | Generate new association token |
| `vibe sync token revoke` | Revoke current token |

### API Key Management

| Command | Description |
|---------|-------------|
| `vibe sync keys list` | List all API keys |
| `vibe sync keys add <service> <key>` | Add a new key |
| `vibe sync keys remove <service>` | Remove a key |
| `vibe sync keys usage [--service <name>]` | Show usage stats |
| `vibe sync keys export` | Export keys (encrypted) |
| `vibe sync keys import <file>` | Import keys |

**Options for `add`:**
- `--shared` - Share with all devices
- `--local` - Keep on this device only
- `--environment <name>` - Set environment (prod, dev, test)
- `--description <text>` - Add description

### Skill Synchronization

| Command | Description |
|---------|-------------|
| `vibe sync skills list` | List synced skills |
| `vibe sync skills push` | Push skill configs to all devices |
| `vibe sync skills pull` | Pull skill configs from all devices |
| `vibe sync skills install <name> --all` | Install skill on all devices |
| `vibe sync skills update --all` | Update all skills on all devices |

### Workspace Synchronization

| Command | Description |
|---------|-------------|
| `vibe sync workspace push` | Push entire workspace |
| `vibe sync workspace pull` | Pull latest workspace |
| `vibe sync project push` | Push current project |
| `vibe sync project pull` | Pull current project |
| `vibe sync config push` | Push configs only (no code) |
| `vibe sync config pull` | Pull configs only |

**Options:**
- `--exclude <pattern>` - Exclude files matching pattern
- `--include <pattern>` - Include only matching files
- `--force` - Overwrite without prompt
- `--dry-run` - Show what would sync

### Task Orchestration

| Command | Description |
|---------|-------------|
| `vibe run --on <device> --script <path>` | Run script on specific device |
| `vibe run --best --script <path>` | Run on best available device |
| `vibe tasks list` | List running/completed tasks |
| `vibe tasks show <id>` | Show task details |
| `vibe tasks cancel <id>` | Cancel a task |
| `vibe devices capabilities` | Show all device capabilities |

### Status & Monitoring

| Command | Description |
|---------|-------------|
| `vibe sync status` | Show sync status |
| `vibe sync status --detailed` | Detailed status |
| `vibe sync logs` | Show sync logs |
| `vibe sync logs --follow` | Follow logs in real-time |
| `vibe sync health` | Check sync health |

### Configuration

| Command | Description |
|---------|-------------|
| `vibe sync config show` | Show current configuration |
| `vibe sync config set <key> <value>` | Set configuration |
| `vibe sync config reset` | Reset to defaults |
| `vibe sync encrypt --rotate` | Rotate encryption keys |

## Configuration Options

Edit `~/.vibe/sync/config.yaml` or use `vibe sync config set`:

```yaml
# ~/.vibe/sync/config.yaml

# Sync settings
sync:
  enabled: true
  interval: 300  # seconds (5 minutes)
  auto_push: true
  auto_pull: true
  
# What to sync
sync_options:
  skills: true
  workspace: true
  api_keys: true
  session_state: true
  
# Exclude patterns
exclude:
  - "*.log"
  - "*.tmp"
  - "node_modules/"
  - "venv/"
  - ".git/"
  - "__pycache__/"
  
# Size limits
limits:
  max_file_size: 10485760  # 10MB
  max_sync_size: 1073741824  # 1GB
  
# Encryption
encryption:
  enabled: true
  algorithm: AES-256-GCM
  
# Network
network:
  timeout: 30
  retries: 3
  p2p_enabled: true
  server_url: null  # Set to use central server
  
# Device settings
device:
  name: auto  # or custom name
  auto_approve: false  # Require manual approval for new devices
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `VIBE_SYNC_INTERVAL` | Sync interval in seconds | 300 |
| `VIBE_SYNC_ENABLED` | Enable/disable sync | true |
| `VIBE_SYNC_SERVER` | Central server URL | null (P2P mode) |
| `VIBE_SYNC_DEBUG` | Enable debug logging | false |
| `VIBE_SYNC_ENCRYPTION_KEY` | Custom encryption key | auto-generated |

## Examples

### Example 1: Multi-Device Setup
```bash
# On laptop
vibe sync init
# Note the association token: abc123-xyz456

# On desktop
vibe sync init
vibe sync associate
# Enter token: abc123-xyz456

# On both devices
vibe sync keys add groq gsk_xxxxxx --shared
vibe sync start --interval 5m
```

### Example 2: Run Heavy Task on Server
```bash
# List devices
vibe sync devices list

# Run training on your GPU server
vibe run --on gpu-server --script train_model.py --wait

# Check results
vibe tasks show <task-id>
```

### Example 3: Share Skills Across Team
```bash
# Install a custom skill on all your devices
vibe sync skills install my-custom-skill --all

# Update all skills everywhere
vibe sync skills update --all
```

### Example 4: Selective Sync
```bash
# Sync only config files, not code
vibe sync config push --exclude "*.py" --exclude "*.js"

# Sync only specific project
cd ~/projects/important-one
vibe sync project push
```

## Data Directory Structure

```
~/.vibe/sync/
├── config.yaml              # Main configuration
├── identity.yaml            # User and device identity
├── vault.enc                # Encrypted API keys
├── devices.yaml             # Associated devices
├── skills/
│   ├── installed.yaml        # Installed skills manifest
│   └── configs/             # Skill configurations
│       └── <skill-name>.yaml
├── workspace/
│   ├── manifest.yaml        # Workspace manifest
│   └── projects/
│       └── <project-hash>/
│           ├── files.yaml    # File metadata
│           └── state.yaml    # Project state
├── sessions/
│   └── <session-id>.yaml    # Session state
├── tasks/
│   └── <task-id>.yaml       # Task definitions
├── logs/
│   └── sync-<date>.log      # Sync operation logs
└── cache/
    └── <hash>               # Temporary cache files
```

## Security

### Encryption
All sensitive data is encrypted using AES-256-GCM:
- API keys
- Environment variables
- Session data (optional)
- Configuration secrets

### Key Management
- Master encryption key generated on `vibe sync init`
- Stored in `~/.vibe/sync/.encryption_key` (protected by filesystem permissions)
- Can be rotated with `vibe sync encrypt --rotate`

### Device Approval
By default, new devices require manual approval:
```bash
# On existing device
vibe sync devices approve <new-device-id>

# Or disable approval requirement
vibe sync config set device.auto_approve true
```

### Audit Trail
All sync operations are logged:
```bash
vibe sync logs
vibe sync logs --follow
vibe sync logs --filter errors
```

## Troubleshooting

### Common Issues

**"Device not associated"**
```bash
vibe sync associate
# or
vibe sync token generate
```

**"Sync failed: connection refused"**
```bash
# Check if other devices are online
vibe sync devices list

# Try manual sync
vibe sync now

# Check logs
vibe sync logs
```

**"Permission denied"**
```bash
# Ensure ~/.vibe/sync/ has correct permissions
chmod 700 ~/.vibe/sync/
chmod 600 ~/.vibe/sync/.encryption_key
```

**"Encryption key not found"**
```bash
# Reinitialize sync
vibe sync init --force
```

### Debug Mode
```bash
# Enable debug logging
VIBE_SYNC_DEBUG=true vibe sync now

# Or via config
vibe sync config set debug true
```

## Architecture

### Peer-to-Peer Mode (Default)
```
┌─────────────────────────────────────────────────────────────┐
│                    Local Network Sync                           │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐              │
│  │ Laptop   │◄────►│ Desktop  │◄────►│ Server   │              │
│  │          │     │          │     │          │              │
│  │ vibe +   │     │ vibe +   │     │ vibe +   │              │
│  │ vibe-   │     │ vibe-   │     │ vibe-   │              │
│  │ sync    │     │ sync    │     │ sync    │              │
│  └────┬─────┘     └────┬─────┘     └────┬─────┘              │
│       │                │                │                    │
│       └────────────────┴────────────────┘                    │
│                    │                                         │
│         ┌──────────▼──────────┐                            │
│         │   Sync Protocol      │                            │
│         │  - Device Discovery   │                            │
│         │  - Direct File Sync   │                            │
│         │  - Conflict Resolution │                            │
│         └──────────────────────┘                            │
└─────────────────────────────────────────────────────────────┘
```

### Central Server Mode (Optional)
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Laptop    │     │  Desktop    │     │   Server    │
│             │     │             │     │             │
│  vibe +     │────►│             │────►│             │
│  vibe-     │     │  vibe +     │     │  vibe +     │
│  sync      │     │  vibe-     │     │  vibe-     │
└─────────────┘     │  sync      │     │  sync      │
                     └──────┬──────┘     └──────┬──────┘
                            │                  │
                            ▼                  ▼
                     ┌──────────────────────────┐
                     │      Vibe Sync Server     │
                     │  (Self-hosted or Cloud)    │
                     └──────────────────────────┘
```

## Performance

### Sync Speed
- Small projects (<100 files): <1 second
- Medium projects (<1000 files): 1-5 seconds
- Large projects: Configurable, with progress display

### Memory Usage
- Base: ~10MB
- Per synced project: ~1MB metadata
- Encryption: ~50MB for large files during sync

### Network Usage
- Initial sync: Full transfer
- Subsequent syncs: Delta sync (only changes)
- Compression: Enabled by default

## Extensibility

### Plugins
Create custom storage backends:

```python
# ~/.vibe/sync/plugins/my_plugin.py
from vibe_sync.plugins import BaseStorage

class MyCloudStorage(BaseStorage):
    def __init__(self):
        self.name = "my_cloud"
        
    def push(self, path, data):
        # Upload to your cloud
        pass
        
    def pull(self, path):
        # Download from your cloud
        pass
        
    def list(self, path):
        # List files
        pass

# Register in config.yaml
plugins:
  storage:
    my_cloud:
      module: my_plugin.MyCloudStorage
      config:
        api_key: xxxxxx
```

### Custom Sync Rules
```yaml
# ~/.vibe/sync/rules.yaml
rules:
  - name: "Always sync Python"
    pattern: "*.py"
    sync: true
    encrypt: false
    
  - name: "Never sync cache"
    pattern: "cache/"
    sync: false
    
  - name: "Encrypt env files"
    pattern: ".env*"
    sync: true
    encrypt: true
    
  - name: "Large files on demand"
    pattern: "*.bin"
    sync: manual
    max_size: 50mb
```

## Comparison

| Feature | vibe-sync | VS Code Settings Sync | JetBrains IDE | Dotfiles |
|---------|-----------|----------------------|--------------|----------|
| Cross-IDE | ✅ Yes | ❌ VS Code only | ❌ JetBrains only | ✅ Yes |
| API Keys | ✅ Yes | ❌ No | ⚠️ Limited | ❌ No |
| Skills/Plugins | ✅ Yes | ❌ No | ⚠️ Partial | ❌ No |
| Workspace State | ✅ Yes | ❌ No | ✅ Yes | ❌ No |
| Distributed Tasks | ✅ Yes | ❌ No | ❌ No | ❌ No |
| End-to-End Encryption | ✅ Yes | ✅ Yes | ✅ Yes | ⚠️ Manual |
| Self-Hostable | ✅ Yes | ❌ No | ❌ No | ✅ Yes |
| Offline Support | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |
| Free | ✅ Yes | ✅ Yes | ⚠️ Paid IDE | ✅ Yes |

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `python -m pytest tests/`
5. Submit a pull request

## License

MIT License - Copyright (c) 2026 Mistral AI

Permission is hereby granted, free of charge, to any person obtaining a copy...

## Support

- **Documentation**: https://github.com/vibe-community/vibe-sync
- **Issues**: https://github.com/vibe-community/vibe-sync/issues
- **Discussions**: https://github.com/vibe-community/vibe-sync/discussions

---

**Generated:** 2026-08-29
**Version:** 0.1.0
**Status:** MVP Development
