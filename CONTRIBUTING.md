# Contributing to QuirkAI QKD Distillation Engine

We welcome contributions to the QKD Distillation Engine! This document provides guidelines for contributors.

## Development Setup

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/your-username/QTquirk-main.git
   cd QTquirk-main
   ```
3. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```

## Code Style

- Follow PEP 8 style guidelines
- Use 4 spaces for indentation
- Maximum line length: 88 characters (Black formatter)
- Include docstrings for all public functions and classes
- Use type hints where applicable

## Testing

- Run the test suite before submitting:
  ```bash
  python comprehensive_test_suite.py
  python integrated_test_suite.py
  ```
- Ensure all tests pass
- Add new tests for new features

## Submission Process

1. Create a feature branch: `git checkout -b feature-name`
2. Make your changes with clear, commit messages
3. Run tests and ensure they pass
4. Push to your fork: `git push origin feature-name`
5. Create a pull request with:
   - Clear description of changes
   - Reference to related issues
   - Testing instructions

## Security Considerations

This is a cryptographic library. All contributions must:
- Maintain information-theoretic security
- Follow established QKD protocols
- Include proper security analysis
- Pass comprehensive security validation

## Documentation

- Update README.md for user-facing changes
- Add inline documentation for complex algorithms
- Include mathematical proofs for new protocols

## License

By contributing, you agree to license your contributions under the MIT License.
