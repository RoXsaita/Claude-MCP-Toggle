#!/usr/bin/env python3
"""
Test suite for MCP staging system using TDD methodology
Tests for .claude/settings.local.json integration
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
import subprocess

# Import the module we're testing
import mcp_stage

class TestConfigurationStructure:
    """Test the updated configuration structure for .claude/settings.local.json"""
    
    def test_mcp_config_path_points_to_claude_settings(self):
        """Test that MCP_CONFIG points to .claude/settings.local.json"""
        # This test will fail initially since current code uses .mcp.json
        expected_path = Path.cwd() / '.claude' / 'settings.local.json'
        assert mcp_stage.MCP_CONFIG == expected_path
    
    def test_load_config_handles_claude_settings_structure(self):
        """Test that load_config() works with enabledMcpjsonServers array format"""
        # Create a temporary directory structure
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {
                    "allow": [
                        "Bash(npm search:*)",
                        "WebSearch", 
                        "Bash(npx:*)"
                    ]
                },
                "enabledMcpjsonServers": [
                    "notion",
                    "playwright"
                ]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)
            
            # Patch MCP_CONFIG to point to our test file
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                result = mcp_stage.load_config()
                assert result == test_config
                assert 'enabledMcpjsonServers' in result
                assert isinstance(result['enabledMcpjsonServers'], list)
    
    def test_save_config_preserves_non_mcp_settings(self):
        """Test that save_config() preserves permissions and other settings"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            original_config = {
                "permissions": {
                    "allow": [
                        "Bash(npm search:*)",
                        "WebSearch", 
                        "Bash(npx:*)"
                    ]
                },
                "enabledMcpjsonServers": [
                    "notion"
                ],
                "otherSetting": "should_be_preserved"
            }
            
            # Write initial config
            with open(settings_file, 'w') as f:
                json.dump(original_config, f, indent=2)
            
            # Modify config
            modified_config = original_config.copy()
            modified_config['enabledMcpjsonServers'] = ['notion', 'playwright']
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                mcp_stage.save_config(modified_config)
                
                # Verify it was saved correctly
                with open(settings_file, 'r') as f:
                    saved_config = json.load(f)
                
                assert saved_config['permissions'] == original_config['permissions']
                assert saved_config['otherSetting'] == original_config['otherSetting']
                assert saved_config['enabledMcpjsonServers'] == ['notion', 'playwright']


class TestServerDiscovery:
    """Test server discovery integration with 'claude mcp list' command"""
    
    def test_parse_claude_mcp_list_output(self):
        """Test parsing of 'claude mcp list' command output"""
        sample_output = """Checking MCP server health...

firecrawl: npx -y firecrawl-mcp - ✓ Connected
roxsa-oracle: /path/to/.venv/bin/roxsa-mcp-server --stdio - ✓ Connected
filesystem: npx -y @modelcontextprotocol/server-filesystem /path - ✓ Connected"""
        
        expected_servers = ['firecrawl', 'roxsa-oracle', 'filesystem']
        result = mcp_stage.parse_claude_mcp_list(sample_output)
        assert result == expected_servers
    
    def test_get_available_servers_calls_claude_mcp_list(self):
        """Test that get_available_servers() calls the claude mcp list command"""
        mock_output = "firecrawl: npx -y firecrawl-mcp - ✓ Connected\n"
        
        with patch('subprocess.run') as mock_run:
            mock_result = MagicMock()
            mock_result.stdout = mock_output
            mock_result.returncode = 0
            mock_run.return_value = mock_result
            
            servers = mcp_stage.get_available_servers()
            
            mock_run.assert_called_once_with(
                ['claude', 'mcp', 'list'],
                capture_output=True,
                text=True
            )
            assert 'firecrawl' in servers
    
    def test_get_available_servers_handles_command_failure(self):
        """Test that get_available_servers() handles command failures gracefully"""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(1, 'claude')
            
            servers = mcp_stage.get_available_servers()
            assert servers == []


class TestSelectiveBackup:
    """Test selective backup mechanism"""
    
    def test_backup_created_only_when_server_list_changes(self):
        """Test that backup is created only when enabledMcpjsonServers changes"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            backup_file = claude_dir / 'settings.local.json.backup'
            
            original_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion"]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(original_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                # First call should create backup
                mcp_stage.create_backup_if_servers_changed(['playwright'])
                assert backup_file.exists()
                
                # Remove backup for next test
                backup_file.unlink()
                
                # Second call with same servers should NOT create backup
                mcp_stage.create_backup_if_servers_changed(['notion'])
                assert not backup_file.exists()
    
    def test_backup_preserves_complete_settings_structure(self):
        """Test that backup preserves the complete settings structure"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            backup_file = claude_dir / 'settings.local.json.backup'
            
            original_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion"],
                "customSetting": "preserved"
            }
            
            with open(settings_file, 'w') as f:
                json.dump(original_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                mcp_stage.create_backup_if_servers_changed(['playwright'])
                
                with open(backup_file, 'r') as f:
                    backup_config = json.load(f)
                
                assert backup_config == original_config


class TestErrorHandling:
    """Test error handling and edge cases"""
    
    def test_stage_out_nonexistent_server(self):
        """Test staging out a server that doesn't exist"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["playwright"]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                result = mcp_stage.stage_out('nonexistent')
                assert result is False
    
    def test_stage_in_unavailable_server(self):
        """Test staging in a server that's not available"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["playwright"]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                with patch('mcp_stage.get_available_servers', return_value=['playwright']):
                    result = mcp_stage.stage_in('unavailable')
                    assert result is False
    
    def test_load_config_missing_file(self):
        """Test loading config when file doesn't exist"""
        with patch('mcp_stage.MCP_CONFIG', Path('/nonexistent/path')):
            result = mcp_stage.load_config()
            assert result == {}


class TestStagingLogic:
    """Test updated staging logic for enabledMcpjsonServers array"""
    
    def test_stage_out_removes_from_enabled_servers_array(self):
        """Test that stage_out() removes server from enabledMcpjsonServers array"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion", "playwright"]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                result = mcp_stage.stage_out('notion')
                assert result is True
                
                # Verify config was updated
                updated_config = mcp_stage.load_config()
                assert 'notion' not in updated_config['enabledMcpjsonServers']
                assert 'playwright' in updated_config['enabledMcpjsonServers']
    
    def test_stage_in_adds_to_enabled_servers_array(self):
        """Test that stage_in() adds server to enabledMcpjsonServers array"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["playwright"]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                # Mock available servers
                with patch('mcp_stage.get_available_servers', return_value=['notion', 'playwright']):
                    result = mcp_stage.stage_in('notion')
                    assert result is True
                    
                    # Verify config was updated
                    updated_config = mcp_stage.load_config()
                    assert 'notion' in updated_config['enabledMcpjsonServers']
                    assert 'playwright' in updated_config['enabledMcpjsonServers']
    
    def test_staging_operations_are_idempotent(self):
        """Test that staging operations are idempotent"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()
            
            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion", "playwright"]
            }
            
            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)
            
            with patch('mcp_stage.MCP_CONFIG', settings_file):
                # Stage out twice - should not fail
                assert mcp_stage.stage_out('notion') is True
                assert mcp_stage.stage_out('notion') is False  # Already staged out
                
                # Stage in twice - should not fail
                with patch('mcp_stage.get_available_servers', return_value=['notion', 'playwright']):
                    assert mcp_stage.stage_in('notion') is True
                    assert mcp_stage.stage_in('notion') is False  # Already staged in


class TestCLIFunctions:
    """Test CLI functions for complete coverage"""

    def test_show_help_prints_usage(self, capsys):
        """Test that show_help() prints usage information"""
        mcp_stage.show_help()
        captured = capsys.readouterr()

        assert "MCP Server Staging Tool" in captured.out
        assert "USAGE:" in captured.out
        assert "COMMANDS:" in captured.out
        assert "EXAMPLES:" in captured.out
        assert "python mcp_stage.py list" in captured.out

    def test_list_servers_with_available_and_enabled(self, capsys):
        """Test list_servers() with both available and enabled servers"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()

            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion"]
            }

            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)

            with patch('mcp_stage.MCP_CONFIG', settings_file):
                with patch('mcp_stage.get_available_servers', return_value=['notion', 'playwright']):
                    mcp_stage.list_servers()
                    captured = capsys.readouterr()

                    assert "MCP Server Status" in captured.out
                    assert "Available Servers:" in captured.out
                    assert "Enabled Servers:" in captured.out
                    assert "notion" in captured.out
                    assert "playwright" in captured.out
                    assert "Total: 2 available, 1 enabled" in captured.out

    def test_list_servers_with_no_servers(self, capsys):
        """Test list_servers() when no servers are found"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()

            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": []
            }

            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)

            with patch('mcp_stage.MCP_CONFIG', settings_file):
                with patch('mcp_stage.get_available_servers', return_value=[]):
                    mcp_stage.list_servers()
                    captured = capsys.readouterr()

                    assert "No servers found" in captured.out
                    assert "Total: 0 available, 0 enabled" in captured.out

    def test_main_with_no_arguments(self, capsys):
        """Test main() with no command line arguments"""
        with patch('mcp_stage.sys.argv', ['mcp_stage.py']):
            with patch('mcp_stage.sys.exit') as mock_exit:
                try:
                    mcp_stage.main()
                except IndexError:
                    # Expected - sys.exit() is mocked so execution continues
                    pass
                mock_exit.assert_called_once_with(1)
                captured = capsys.readouterr()
                assert "MCP Server Staging Tool" in captured.out

    def test_main_with_list_command(self, capsys):
        """Test main() with list command"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()

            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion"]
            }

            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)

            with patch('mcp_stage.sys.argv', ['mcp_stage.py', 'list']):
                with patch('mcp_stage.MCP_CONFIG', settings_file):
                    with patch('mcp_stage.get_available_servers', return_value=['notion']):
                        mcp_stage.main()
                        captured = capsys.readouterr()
                        assert "MCP Server Status" in captured.out

    def test_main_with_help_command(self, capsys):
        """Test main() with help command"""
        with patch('mcp_stage.sys.argv', ['mcp_stage.py', 'help']):
            mcp_stage.main()
            captured = capsys.readouterr()
            assert "MCP Server Staging Tool" in captured.out
            assert "USAGE:" in captured.out

    def test_main_with_out_command(self, capsys):
        """Test main() with out command"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()

            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": ["notion"]
            }

            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)

            with patch('mcp_stage.sys.argv', ['mcp_stage.py', 'out', 'notion']):
                with patch('mcp_stage.MCP_CONFIG', settings_file):
                    mcp_stage.main()
                    captured = capsys.readouterr()
                    assert "Disabled: notion" in captured.out

    def test_main_with_in_command(self, capsys):
        """Test main() with in command"""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            claude_dir = temp_path / '.claude'
            claude_dir.mkdir()

            settings_file = claude_dir / 'settings.local.json'
            test_config = {
                "permissions": {"allow": ["WebSearch"]},
                "enabledMcpjsonServers": []
            }

            with open(settings_file, 'w') as f:
                json.dump(test_config, f, indent=2)

            with patch('mcp_stage.sys.argv', ['mcp_stage.py', 'in', 'notion']):
                with patch('mcp_stage.MCP_CONFIG', settings_file):
                    with patch('mcp_stage.get_available_servers', return_value=['notion']):
                        mcp_stage.main()
                        captured = capsys.readouterr()
                        assert "Enabled: notion" in captured.out

    def test_main_with_invalid_command(self, capsys):
        """Test main() with invalid command"""
        with patch('mcp_stage.sys.argv', ['mcp_stage.py', 'invalid']):
            with patch('mcp_stage.sys.exit') as mock_exit:
                mcp_stage.main()
                mock_exit.assert_called_once_with(1)
                captured = capsys.readouterr()
                assert "Invalid command" in captured.out

    def test_main_with_command_missing_server_name(self, capsys):
        """Test main() with out command but missing server name"""
        with patch('mcp_stage.sys.argv', ['mcp_stage.py', 'out']):
            with patch('mcp_stage.sys.exit') as mock_exit:
                mcp_stage.main()
                mock_exit.assert_called_once_with(1)
                captured = capsys.readouterr()
                assert "Invalid command or missing server name" in captured.out