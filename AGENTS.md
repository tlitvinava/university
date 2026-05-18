# AGENTS.md - Guidelines for AI Coding Agents

This file provides guidelines for AI agents working on the university_labs codebase.

## Repository Overview

This is a university laboratory work repository containing projects in:
- **Shell/Bash** (OSiSP labs)
- **C++ with Qt** (OAIP labs)  
- **Python/Django** (IGI labs)
- **JavaScript/React** (STRWEB labs)
- **SQL** (DB labs)
- **Rust** (MTran labs)

## Build/Test/Lint Commands

### Bash/Shell Scripts
```bash
./scriptname.sh                    # Run script
bash -n scriptname.sh              # Check syntax
bash -x scriptname.sh              # Debug mode
```

### C++ (Qt Projects)
```bash
cd build_directory && qmake ../project.pro && make
./executable_name
```

### Python/Django
```bash
python manage.py runserver
python manage.py test
python manage.py test appname.tests.TestClassName.test_method_name
python -m py_compile filename.py
```

### JavaScript/React
```bash
npm install && npm run dev
npm run build && npm run lint
npm test
npm test -- ComponentName.test.js
```

### Rust
```bash
cargo build && cargo run
cargo test && cargo test test_name
cargo check && cargo fmt
```

## Code Style Guidelines

### General Principles
- Use clear, descriptive variable and function names
- Add comments in Russian for educational context
- Keep functions focused and modular
- Follow existing code patterns in each project

### Bash/Shell
- Use `#!/bin/bash` shebang
- Quote variables: `"$variable"`
- Use `local` for function variables
- Function names: lowercase with underscores (e.g., `get_terminal_size`)
- Constants: UPPERCASE with underscores
- Indent with 4 spaces

### C++
- Class names: PascalCase (e.g., `Line`, `MainWindow`)
- Methods/Functions: camelCase (e.g., `paintEvent`, `drawR`)
- Private members: prefix with underscore or descriptive naming
- Use spaces around operators
- Opening brace on new line for classes/functions
- Comments in Russian explaining logic

### Python
- Follow PEP 8
- Use snake_case for functions and variables
- Use PascalCase for classes
- 4 spaces for indentation
- Maximum line length: 100 characters
- Use docstrings for modules and functions

### JavaScript/React
- Use ES6+ syntax
- Components: PascalCase (e.g., `ServiceList`, `AuthProvider`)
- Functions/Variables: camelCase (e.g., `fetchServices`, `useAuth`)
- Hooks: prefix with `use` (e.g., `useState`, `useEffect`)
- 4 spaces for indentation
- Use const/let instead of var
- Destructure props when possible

### SQL
- Keywords: UPPERCASE (SELECT, FROM, WHERE)
- Table/Column names: lowercase with underscores
- One clause per line for complex queries
- Use meaningful aliases

### Rust
- Follow rustfmt defaults
- Functions/Variables: snake_case
- Types/Structs: PascalCase
- Constants: SCREAMING_SNAKE_CASE
- Use `cargo fmt` before committing

## Error Handling

### Bash
- Check command exit codes: `if [ $? -ne 0 ]; then ...`
- Use `set -e` for early exit on errors (optional)
- Trap signals for cleanup: `trap cleanup INT TERM EXIT`

### C++
- Check return values
- Use try-catch for Qt exceptions
- Validate pointers before dereferencing

### Python
- Use try-except blocks
- Log errors appropriately
- Don't catch bare exceptions

### JavaScript
- Use try-catch for async operations
- Check for null/undefined
- Handle Promise rejections

## Git Workflow

- Commit messages: Clear, concise descriptions in English or Russian
- Don't commit: `node_modules/`, `.venv/`, `target/`, build artifacts
- Check `.gitignore` exists for each technology
- Never commit secrets or credentials

## Testing Guidelines

- Write tests for complex logic
- Test edge cases
- Keep tests independent
- Use descriptive test names
- Run tests before committing

## Documentation

- Add README.md for each lab explaining:
  - Purpose of the project
  - How to run
  - Any dependencies
- Use comments to explain non-obvious code
- Keep documentation in sync with code

## Security Reminders

- Never hardcode passwords or API keys
- Validate all inputs
- Use parameterized queries for SQL
- Sanitize user input in web apps
- Check file permissions before execution (`chmod +x` for scripts)

## Project-Specific Notes

### Current Active Project (OSiSP/LR1)
- Bash screensaver clock script
- Uses tput for terminal control
- Multiplicative random number generator
- Position updates every 10 seconds
