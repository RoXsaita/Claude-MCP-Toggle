#!/usr/bin/env python3
"""
MCP Server Staging Tool
Works with global ~/.claude.json
Supports configuration-agnostic design for any server combination
"""

import json
import sys
import subprocess
from pathlib import Path
from datetime import datetime

# Global Claude configuration file
MCP_CONFIG = Path.home() / ".claude.json"
BACKUP_DIR = Path.home() / ".claude" / "backups"


def load_config():
    """Load ~/.claude.json"""
    if not MCP_CONFIG.exists():
        return {}

    with open(MCP_CONFIG, "r") as f:
        return json.load(f)


def save_config(data):
    """Save ~/.claude.json"""
    # Ensure parent directory exists
    MCP_CONFIG.parent.mkdir(exist_ok=True)

    with open(MCP_CONFIG, "w") as f:
        json.dump(data, f, indent=2)


def parse_claude_mcp_list(output):
    """Parse output from 'claude mcp list' command"""
    servers = []
    lines = output.strip().split("\n")

    for line in lines:
        # Look for lines with server info: "servername: command - ✓ Connected"
        if ":" in line and "✓ Connected" in line:
            server_name = line.split(":")[0].strip()
            if server_name and not server_name.startswith("Checking"):
                servers.append(server_name)

    return servers


def get_available_servers():
    """Get list of available servers from 'claude mcp list' command"""
    try:
        result = subprocess.run(
            ["claude", "mcp", "list"], capture_output=True, text=True
        )
        if result.returncode == 0:
            return parse_claude_mcp_list(result.stdout)
        else:
            print(f"⚠️  Warning: claude mcp list failed with code {result.returncode}")
            return []
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"⚠️  Warning: Could not run 'claude mcp list': {e}")
        return []


def get_current_project_path():
    """Get the current project path (parent of current working directory)"""
    return str(Path.cwd().parent)


def get_project_config(config):
    """Get project-specific configuration"""
    project_path = get_current_project_path()
    projects = config.get("projects", {})
    return projects.get(project_path, {})


def get_enabled_servers(config):
    """Get list of enabled servers from project's mcpServers section"""
    project_config = get_project_config(config)
    mcp_servers = project_config.get("mcpServers", {})
    return list(mcp_servers.keys())


def find_server_in_backup(server_name, backup_data):
    """Find server configuration in backup data"""
    config = backup_data.get("config", {})
    project_path = get_current_project_path()
    projects = config.get("projects", {})
    project_config = projects.get(project_path, {})
    mcp_servers = project_config.get("mcpServers", {})

    # Case-insensitive search
    for server_key, server_config in mcp_servers.items():
        if server_key.lower() == server_name.lower():
            return server_key, server_config

    return None, None


def get_latest_backup_with_server(server_name):
    """Find the most recent backup that contains the specified server"""
    if not BACKUP_DIR.exists():
        return None, None, None

    backup_files = sorted(
        BACKUP_DIR.glob("claude_config_*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )

    for backup_path in backup_files:
        try:
            with open(backup_path, "r") as f:
                backup_data = json.load(f)

            server_key, server_config = find_server_in_backup(server_name, backup_data)
            if server_key and server_config:
                return backup_path, server_key, server_config

        except (json.JSONDecodeError, KeyError, IOError) as e:
            print(f"⚠️  Warning: Could not read backup {backup_path}: {e}")
            continue

    return None, None, None


def create_timestamped_backup(config, reason="server_change"):
    """Create a timestamped backup of the current configuration"""
    # Ensure backup directory exists
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # Create timestamp in YYYYMMDD-HHMMSS format
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_filename = f"claude_config_{timestamp}.json"
    backup_path = BACKUP_DIR / backup_filename

    # Save backup with metadata
    backup_data = {"timestamp": timestamp, "reason": reason, "config": config}

    with open(backup_path, "w") as f:
        json.dump(backup_data, f, indent=2)

    print(f"📦 Backup created: {backup_path}")

    # Cleanup old backups (keep last 10)
    cleanup_old_backups()

    return backup_path


def cleanup_old_backups(max_backups=10):
    """Keep only the most recent backups"""
    if not BACKUP_DIR.exists():
        return

    backup_files = sorted(
        BACKUP_DIR.glob("claude_config_*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )

    # Remove oldest backups beyond max_backups
    for old_backup in backup_files[max_backups:]:
        old_backup.unlink()
        print(f"🗑️  Cleaned up old backup: {old_backup.name}")


def create_backup_if_servers_changed(config, new_enabled):
    """Create backup only if the server list has changed"""
    current_enabled = set(get_enabled_servers(config))
    new_enabled_set = set(new_enabled)

    # Only create backup if servers changed
    if current_enabled != new_enabled_set:
        create_timestamped_backup(config, "server_staged_out")


def list_servers():
    """List all servers (available, enabled)"""
    data = load_config()
    enabled = get_enabled_servers(data)
    available = get_available_servers()

    print(f"\n📋 MCP Server Status (config: {MCP_CONFIG})")
    print("=" * 60)

    if available:
        print("\n🔍 Available Servers:")
        enabled_lower = [s.lower() for s in enabled]
        for name in sorted(available):
            status = "🟢 enabled" if name.lower() in enabled_lower else "⚪ disabled"
            print(f"  • {name} ({status})")

    if enabled:
        print("\n🟢 Enabled Servers:")
        for name in sorted(enabled):
            print(f"  • {name}")

    if not available and not enabled:
        print("\n  No servers found")

    print(f"\n📊 Total: {len(available)} available, {len(enabled)} enabled")


def stage_out(server_name):
    """Disable server by removing from mcpServers"""
    data = load_config()
    project_config = get_project_config(data)
    mcp_servers = project_config.get("mcpServers", {})

    # Find server (case-insensitive)
    server_key = None
    for key in mcp_servers.keys():
        if key.lower() == server_name.lower():
            server_key = key
            break

    if not server_key:
        print(f"❌ Server '{server_name}' not found in enabled servers")
        available = get_enabled_servers(data)
        print(f"Enabled servers: {', '.join(available) if available else 'none'}")
        return False

    # Create backup BEFORE making changes
    create_backup_if_servers_changed(
        data, [k for k in mcp_servers.keys() if k != server_key]
    )

    # Remove server from mcpServers
    del mcp_servers[server_key]

    # Update the project configuration
    project_path = get_current_project_path()
    data.setdefault("projects", {})[project_path] = project_config
    project_config["mcpServers"] = mcp_servers
    save_config(data)

    print(f"🔴 Disabled: {server_key}")
    print("🔄 Restart Claude Code for changes to take effect")
    return True


def stage_in(server_name):
    """Enable server by restoring it from the most recent backup that contains it"""
    data = load_config()

    # Check if server is already enabled
    enabled = get_enabled_servers(data)
    enabled_lower = [s.lower() for s in enabled]
    if server_name.lower() in enabled_lower:
        print(f"✅ Server '{server_name}' is already enabled")
        return True

    # Find server in backups
    backup_path, server_key, server_config = get_latest_backup_with_server(server_name)

    if not backup_path:
        print(f"❌ Cannot find '{server_name}' in any backup files")

        # List available backups
        if BACKUP_DIR.exists():
            backup_files = list(BACKUP_DIR.glob("claude_config_*.json"))
            if backup_files:
                print(f"📁 Available backups: {len(backup_files)} files")
                print(
                    "💡 Use 'python mcp_stage.py list' to see currently available servers"
                )
            else:
                print("📁 No backup files found")
        else:
            print("📁 No backup directory found")

        return False

    # Create backup before making changes
    create_timestamped_backup(data, f"before_staging_in_{server_name}")

    # Add server to current configuration
    project_path = get_current_project_path()
    project_config = get_project_config(data)
    mcp_servers = project_config.get("mcpServers", {})

    # Add the server configuration
    mcp_servers[server_key] = server_config

    # Update the project configuration
    data.setdefault("projects", {})[project_path] = project_config
    project_config["mcpServers"] = mcp_servers
    save_config(data)

    print(f"🟢 Enabled: {server_key}")
    print(f"📦 Restored from backup: {backup_path.name}")
    print("🔄 Restart Claude Code for changes to take effect")
    return True


def restore_from_backup():
    """Restore configuration from backup"""
    backup_path = MCP_CONFIG.parent / f"{MCP_CONFIG.name}.backup"
    if not backup_path.exists():
        print(f"❌ No backup found at {backup_path}")
        return False

    try:
        # Copy backup to main config
        with open(backup_path, "r") as f:
            backup_data = json.load(f)
        save_config(backup_data)
        print(f"✅ Restored configuration from {backup_path}")
        print("🔄 Restart Claude Code for changes to take effect")
        return True
    except Exception as e:
        print(f"❌ Failed to restore from backup: {e}")
        return False


def show_help():
    """Show help information"""
    print("🔧 MCP Server Staging Tool")
    print("=" * 40)
    print("Works with ~/.claude.json")
    print("Integrates with 'claude mcp list' for server discovery")
    print()
    print("USAGE:")
    print("  python mcp_stage.py COMMAND [SERVER_NAME]")
    print()
    print("COMMANDS:")
    print("  list                    Show all servers (available vs enabled)")
    print("  out SERVER_NAME         Disable server (removes from config)")
    print("  in SERVER_NAME          Enable server (restores from backup)")
    print("  restore                 Restore from backup (re-enables all servers)")
    print("  help                    Show this help")
    print()
    print("EXAMPLES:")
    print("  python mcp_stage.py list")
    print("  python mcp_stage.py out Ref")
    print("  python mcp_stage.py in Ref")
    print("  python mcp_stage.py restore")
    print()
    print("FEATURES:")
    print("  • Timestamped backups (automatic cleanup)")
    print("  • Selective server restore from backup history")
    print("  • Server validation via 'claude mcp list'")
    print("  • Preserves all non-MCP settings")
    print("  • Idempotent operations")
    print()
    print("⚠️  NOTE: Staging OUT creates backup before removing server.")
    print("    Use 'in SERVER_NAME' to restore specific servers from backup.")
    print("    Backups are stored in ~/.claude/backups/ with timestamps.")


def main():
    """Simple command line interface"""
    if len(sys.argv) < 2:
        show_help()
        sys.exit(1)

    command = sys.argv[1].lower()

    if command in ["list", "ls"]:
        list_servers()
    elif command in ["help", "--help", "-h"]:
        show_help()
    elif command in ["out", "disable"] and len(sys.argv) > 2:
        server_name = sys.argv[2]
        stage_out(server_name)
    elif command in ["in", "enable"] and len(sys.argv) > 2:
        server_name = sys.argv[2]
        stage_in(server_name)
    elif command in ["restore", "backup"]:
        restore_from_backup()
    else:
        print("❌ Invalid command or missing server name")
        print("Use 'python mcp_stage.py help' for usage information")
        sys.exit(1)


if __name__ == "__main__":
    main()
