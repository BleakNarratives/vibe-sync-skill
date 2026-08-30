# Vibe Sync - Multi-Device Workspace Synchronization

**Version:** 0.1.0 (MVP)  
**Status:** Development  
**License:** MIT  

---

## 🚀 Quick Start

```bash
# Initialize on first device
vibe sync init

# Note the association token displayed
# On second device:
vibe sync associate
# Enter the token from first device

# Add an API key (shared across all devices)
vibe sync keys add groq gsk_xxxxxx --shared

# Start auto-sync
vibe sync start --interval 300
```

---

## ✨ Features

### ✅ Implemented (MVP)
- **Device Identity** - Unique IDs for each device with unified user account
- **Device Management** - List, show, rename, remove devices
- **API Key Vault** - Encrypted storage with shared/local distinction
- **Association Tokens** - Secure device pairing
- **Auto-Sync** - Background synchronization with configurable interval
- **CLI Interface** - Full command-line interface
- **Device Capabilities** - Auto-detection of CPU, memory, GPU, etc.

### 🟡 Planned (Next Versions)
- **Peer-to-Peer Sync** - Direct device-to-device synchronization
- **Workspace Sync** - Project files and state synchronization
- **Skill Sync** - Automatic skill installation across devices
- **Distributed Tasks** - Run scripts on remote devices
- **Session Resumption** - Continue work from any device
- **Conflict Resolution** - Smart merging of changes
- **Rate Limit Tracking** - Prevent API key overuse across devices

---

## 📦 Installation

### From Source (Current)

```bash
# Clone or copy the vibe-sync directory
cd /home/bleaknarratives/The-Werkz/vibe-sync

# Install dependencies
pip install pyyaml cryptography click psutil

# Test it
python3 -m vibe_sync sync init
```

### Future: From Vibe Registry

```bash
vibe skill search vibe-sync
vibe skill install vibe-sync
vibe skill enable vibe-sync
```

---

## 📚 Usage

### Device Management

```bash
# Initialize this device
vibe sync init

# Initialize with custom name
vibe sync init --name my-laptop

# Associate with existing user
vibe sync associate
# (Prompts for token)

# Associate with token
vibe sync associate --token abc123-xyz456

# List all devices
vibe sync devices list

# Show device details
vibe sync devices show <device-id>

# Rename a device
vibe sync devices rename <device-id> new-name

# Remove a device
vibe sync devices remove <device-id>

# Generate new association token
vibe sync token generate

# Revoke current token
vibe sync token revoke
```

### API Key Management

```bash
# Add a shared key (accessible by all devices)
vibe sync keys add groq gsk_xxxxxx --shared

# Add a local key (only on this device)
vibe sync keys add github ghp_xxxxxx --local

# Add with environment and description
vibe sync keys add stripe sk_test_xxxx --shared --environment production \
    --description "Stripe production key"

# List all keys
vibe sync keys list

# Remove a key
vibe sync keys remove groq

# Show usage statistics
vibe sync keys usage
vibe sync keys usage --service groq --period week
```

### Sync Operations

```bash
# Manual sync
vibe sync now

# Start auto-sync (every 5 minutes)
vibe sync start --interval 300

# Stop auto-sync
vibe sync stop

# Check status
vibe sync status

# Detailed status
vibe sync status --detailed

# Check health
vibe sync health

# View logs
vibe sync logs
vibe sync logs --follow
vibe sync logs --limit 100
```

### Configuration

```bash
# Show configuration
vibe sync config show

# Set a configuration value
vibe sync config set sync.interval 600
vibe sync config set device.name my-custom-name
```

---

## 🏗️ Architecture

### Directory Structure

```
~/.vibe/sync/
├── config.yaml              # Main configuration
├── identity.yaml            # User and device identity
├── devices.yaml             # Associated devices
├── .association_token       # Current association token
├── .encryption_key          # Master encryption key
├── vault.enc                # Encrypted API keys
├── key_usage.yaml           # Key usage history
├── logs/
│   └── sync.log             # Sync operation logs
└── cache/
    └── ...                  # Temporary files
```

### Security

- **End-to-End Encryption** - All sensitive data encrypted with AES-256-GCM
- **Per-Device Keys** - Each device has unique encryption key derived from user master key
- **Secure Storage** - Files protected with 600 permissions (owner read/write only)
- **Token-based Association** - Devices associate via secure tokens
- **Usage Tracking** - All key access logged for audit

---

## 🔧 Configuration

Edit `~/.vibe/sync/config.yaml` or use `vibe sync config set`:

```yaml
# Sync settings
sync:
  enabled: true
  interval: 300          # Auto-sync interval in seconds
  auto_push: true
  auto_pull: true

# What to sync (future)
sync_options:
  skills: true
  workspace: true
  api_keys: true
  session_state: false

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
  max_file_size: 10485760    # 10MB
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
  server_url: null

# Device settings
device:
  name: auto
  auto_approve: false
```

---

## 🐛 Troubleshooting

### "Not initialized" Error

```bash
vibe sync init
```

### "Encryption not available" Error

Ensure you have run `vibe sync init` first, which generates encryption keys.

### "Device not found" Error

List available devices first:
```bash
vibe sync devices list
```

### Permission Errors

Ensure `~/.vibe/sync/` has correct permissions:
```bash
chmod 700 ~/.vibe/sync/
chmod 600 ~/.vibe/sync/*
```

---

## 📊 Command Reference

### Main Commands

| Command | Description |
|---------|-------------|
| `vibe sync init` | Initialize sync on this device |
| `vibe sync associate` | Associate with existing user |
| `vibe sync now` | Perform manual sync |
| `vibe sync start` | Start auto-sync |
| `vibe sync stop` | Stop auto-sync |
| `vibe sync status` | Show sync status |
| `vibe sync health` | Check sync health |
| `vibe sync logs` | View sync logs |

### Device Commands

| Command | Description |
|---------|-------------|
| `vibe sync devices list` | List all devices |
| `vibe sync devices show <id>` | Show device details |
| `vibe sync devices remove <id>` | Remove a device |
| `vibe sync devices rename <id> <name>` | Rename a device |

### Token Commands

| Command | Description |
|---------|-------------|
| `vibe sync token generate` | Generate new token |
| `vibe sync token revoke` | Revoke current token |

### Key Commands

| Command | Description |
|---------|-------------|
| `vibe sync keys list` | List all keys |
| `vibe sync keys add <svc> <key>` | Add a key |
| `vibe sync keys remove <svc>` | Remove a key |
| `vibe sync keys usage` | Show usage stats |

### Config Commands

| Command | Description |
|---------|-------------|
| `vibe sync config show` | Show configuration |
| `vibe sync config set <key> <value>` | Set configuration |

---

## 🎯 Roadmap

### 0.1.0 (Current - MVP)
- ✅ Device identity and association
- ✅ API key vault with encryption
- ✅ CLI interface
- ✅ Device capability detection
- ✅ Basic configuration

### 0.2.0 (Next)
- Peer-to-peer device discovery
- Workspace synchronization
- Conflict detection and resolution
- Session state sharing

### 0.3.0
- Distributed task orchestration
- Rate limit tracking across devices
- Skill synchronization
- Plugin system

### 1.0.0
- Full multi-device sync
- Central server option
- Team collaboration features
- Advanced security options

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `python -m pytest tests/`
5. Submit a pull request

---

## 📜 License

MIT License - Copyright (c) 2026 Mistral AI

---

## 🙏 Acknowledgments

- Inspired by VS Code Settings Sync
- Built with Click for CLI
- Encryption via cryptography library
- Device detection via psutil

---

**Generated:** 2026-08-29  
**Version:** 0.1.0  
**Status:** MVP Development
