# Claude MCP Toggle

A simple command-line tool for managing MCP (Model Context Protocol) servers in Claude Code. Toggle servers on/off without losing their configurations through intelligent backup and restore functionality.

## What It Does

Claude MCP Toggle helps you manage MCP servers by:
- **Staging OUT**: Temporarily disable servers (removes from config, keeps backup)
- **Staging IN**: Re-enable servers from backup history
- **List**: View all available and enabled servers
- **Restore**: Restore full configuration from backup

Perfect for developers who need to temporarily disable MCP servers for testing, debugging, or performance reasons without losing their configurations.

## Features

- 🔄 **Smart Toggle System**: Disable servers without losing configurations
- 📦 **Automatic Backups**: Timestamped backups with intelligent cleanup
- 🔍 **Server Discovery**: Integrates with `claude mcp list` command
- ⚡ **Selective Restore**: Restore individual servers from backup history
- 🛡️ **Idempotent Operations**: Safe to run multiple times
- 📊 **Status Overview**: Clear view of available vs enabled servers

## Installation

Clone and run - it's that simple:

```bash
git clone https://github.com/yourusername/Claude-MCP-Toggle.git
cd Claude-MCP-Toggle
python mcp_stage.py help
```

## Usage

### List All Servers
```bash
python mcp_stage.py list
```
Shows available servers from `claude mcp list` and which ones are currently enabled.

### Disable a Server (Stage OUT)
```bash
python mcp_stage.py out ServerName
```
Removes server from configuration and creates a backup.

### Enable a Server (Stage IN)
```bash
python mcp_stage.py in ServerName
```
Restores server configuration from the most recent backup that contains it.

### Restore Full Configuration
```bash
python mcp_stage.py restore
```
Restores the complete configuration from backup.

### Get Help
```bash
python mcp_stage.py help
```

## How It Works

Claude MCP Toggle works by manipulating your `~/.claude.json` configuration file:

1. **Configuration Detection**: Automatically detects your project path and reads the appropriate MCP server configurations
2. **Smart Backups**: Creates timestamped backups in `~/.claude/backups/` before making changes
3. **Server Management**: Adds/removes servers from the `mcpServers` section while preserving all other settings
4. **Backup Cleanup**: Automatically maintains the 10 most recent backups

## File Structure

```
Claude-MCP-Toggle/
├── mcp_stage.py          # Main script
├── tests/
│   └── test_mcp_stage.py # Comprehensive test suite
├── README.md             # This file
├── CONTRIBUTING.md       # Contribution guidelines
└── LICENSE               # MIT License
```

## Requirements

- Python 3.6+
- Claude Code CLI installed and configured
- Access to `~/.claude.json` configuration file

## Examples

### Common Workflow
```bash
# See what's available
python mcp_stage.py list

# Temporarily disable a heavy server for testing
python mcp_stage.py out Ref

# Re-enable when needed
python mcp_stage.py in Ref

# Check status
python mcp_stage.py list
```

### Backup Management
The tool automatically manages backups in `~/.claude/backups/`:
- Creates timestamped backups before changes
- Keeps the 10 most recent backups
- Allows selective server restoration from backup history

## Troubleshooting

### Server Not Found
If you get "Server not found", check:
- Server name spelling (case-insensitive matching supported)
- Run `python mcp_stage.py list` to see available servers
- Ensure Claude Code CLI is working: `claude mcp list`

### Configuration Issues
- Configuration file: `~/.claude.json`
- Backup directory: `~/.claude/backups/`
- The tool preserves all non-MCP settings

### Need to Restart
After toggling servers, restart Claude Code for changes to take effect.

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Support

- Create an issue for bugs or feature requests
- Check existing issues before posting
- Include your Python version and OS in bug reports