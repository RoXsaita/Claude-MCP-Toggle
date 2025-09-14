# Contributing to Claude MCP Toggle

Thank you for your interest in contributing to Claude MCP Toggle! We welcome contributions from the community.

## Getting Started

1. Fork the repository
2. Clone your fork locally:
   ```bash
   git clone https://github.com/yourusername/Claude-MCP-Toggle.git
   cd Claude-MCP-Toggle
   ```
3. Create a new branch for your feature or bugfix:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

No complex setup required! The tool is designed to be simple:

```bash
# Run the tool
python mcp_stage.py help

# Run tests
python -m pytest tests/ -v

# Run specific test
python -m pytest tests/test_mcp_stage.py::TestMCPStage::test_list_servers -v
```

## Running Tests

The project includes comprehensive tests. Run them to ensure your changes don't break existing functionality:

```bash
# Run all tests
python -m pytest tests/

# Run with coverage (if you have pytest-cov installed)
python -m pytest tests/ --cov=. --cov-report=term-missing

# Run specific test class
python -m pytest tests/test_mcp_stage.py::TestMCPStage
```

## Code Style

- Follow Python PEP 8 style guidelines
- Use descriptive variable and function names
- Add docstrings for functions and classes
- Keep functions focused and reasonably sized
- Add comments for complex logic

## Testing Guidelines

- Write tests for new functionality
- Ensure existing tests pass
- Test both success and error cases
- Use descriptive test method names
- Mock external dependencies (file system, subprocess calls)

## Types of Contributions

### Bug Reports
- Use the issue tracker to report bugs
- Include Python version, OS, and steps to reproduce
- Provide the full error message if applicable

### Feature Requests
- Open an issue to discuss new features before implementing
- Explain the use case and benefit
- Consider if it fits the tool's simple, focused design

### Code Contributions
- Start with small, focused changes
- Ensure tests pass
- Update documentation if needed
- Follow the existing code style

## Pull Request Process

1. **Fork and Branch**: Create a feature branch from main
2. **Make Changes**: Implement your feature or fix
3. **Test**: Run the test suite and add new tests
4. **Document**: Update README.md if needed
5. **Commit**: Use clear, descriptive commit messages
6. **Pull Request**: Open a PR with a clear description

### PR Description Template
```markdown
## Summary
Brief description of changes

## Changes
- Specific change 1
- Specific change 2

## Testing
- [ ] All existing tests pass
- [ ] New tests added for new functionality
- [ ] Manual testing completed

## Related Issues
Closes #issue_number (if applicable)
```

## Commit Message Guidelines

Use clear, descriptive commit messages:

```bash
# Good
git commit -m "Add case-insensitive server name matching"
git commit -m "Fix backup cleanup to preserve 10 most recent files"
git commit -m "Update README with troubleshooting section"

# Avoid
git commit -m "fix bug"
git commit -m "update stuff"
git commit -m "wip"
```

## Project Philosophy

Keep these principles in mind when contributing:

- **Simplicity**: The tool should be easy to understand and use
- **Reliability**: Operations should be safe and idempotent
- **Clarity**: Code and documentation should be clear and self-explaining
- **Focused**: Stay within the scope of MCP server management

## File Organization

```
Claude-MCP-Toggle/
├── mcp_stage.py          # Main script - core functionality
├── tests/
│   └── test_mcp_stage.py # Test suite - comprehensive coverage
├── README.md             # User documentation
├── CONTRIBUTING.md       # This file
└── LICENSE               # MIT license
```

## Questions or Need Help?

- Open an issue for questions about contributing
- Check existing issues and PRs before asking
- Be patient and respectful in all communications

## Code of Conduct

- Be respectful and constructive
- Focus on the code and ideas, not personalities
- Help create a welcoming environment for all contributors

Thank you for contributing to Claude MCP Toggle!