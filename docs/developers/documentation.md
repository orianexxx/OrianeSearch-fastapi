# Documentation Guide

This guide explains how to work with the project's documentation system powered by MkDocs with Material theme.

## Overview

The documentation is built using:

- **MkDocs**: Static site generator for project documentation
- **Material Theme**: Modern and responsive design
- **Markdown**: Simple markup language for content creation
- **Automated CI/CD**: Documentation builds and validation in GitHub Actions

## Quick Start

### Building Documentation Locally

To build the documentation for production:

```bash
./scripts/docs/build.sh
```

This will:
- Install dependencies if needed
- Build the static site into the `site/` directory
- Provide build statistics

### Serving Documentation Locally

To serve the documentation for development with live reload:

```bash
./scripts/docs/serve.sh
```

The documentation will be available at http://127.0.0.1:8000

You can customize the host and port:

```bash
./scripts/docs/serve.sh --host 0.0.0.0 --port 8080
```

## Project Structure

```
docs/                           # Documentation source files
├── index.md                   # Homepage
├── architecture/              # Architecture documentation
├── api/                      # API documentation
├── operations/               # Operations and deployment
├── developers/               # Developer guides
├── troubleshooting/          # Help and troubleshooting
├── stylesheets/              # Custom CSS
│   └── extra.css            # Additional styling
└── _audit/                  # Audit and historical files

mkdocs.yml                     # MkDocs configuration
site/                         # Generated static site (git-ignored)
scripts/docs/                 # Documentation build scripts
├── build.sh                 # Build documentation
└── serve.sh                 # Serve documentation locally
```

## Writing Documentation

### Markdown Files

Documentation is written in Markdown format (`.md` files). Place files in the appropriate directory under `docs/`.

### Navigation

Update the `nav` section in `mkdocs.yml` to include new pages:

```yaml
nav:
  - Home: index.md
  - New Section:
    - New Page: new-section/new-page.md
```

### Features Available

The documentation supports:

- **Code syntax highlighting**
- **Admonitions** (notes, warnings, tips)
- **Tabbed content**
- **Search functionality**
- **Responsive design**
- **Dark/light theme toggle**
- **Table of contents**
- **Code copy buttons**

### Example Markdown Features

#### Admonitions

```markdown
!!! note "Information"
    This is a note admonition.

!!! warning "Important"
    This is a warning admonition.

!!! tip "Pro Tip"
    This is a tip admonition.
```

#### Code Blocks

```markdown
```python
def hello_world():
    print("Hello, World!")
```
````

#### Tabbed Content

```markdown
=== "Python"
    ```python
    print("Hello from Python")
    ```

=== "JavaScript"
    ```javascript
    console.log("Hello from JavaScript");
    ```
```

## CI/CD Integration

The documentation is automatically built and validated in GitHub Actions:

- **Build**: Generates static site
- **Link Validation**: Checks for broken links
- **Artifact Upload**: Stores built site as artifact

The CI job runs on every push and pull request.

## Configuration

### MkDocs Configuration

The main configuration is in `mkdocs.yml`:

- **Site information**: Name, description, author
- **Theme settings**: Material theme with custom colors
- **Navigation structure**: Page organization
- **Extensions**: Markdown extensions and features
- **Plugins**: Search and additional functionality

### Custom Styling

Additional CSS can be added to `docs/stylesheets/extra.css` for custom styling.

## Troubleshooting

### Build Failures

If the build fails:

1. Check that all referenced files exist
2. Verify navigation links in `mkdocs.yml`
3. Ensure Markdown syntax is correct
4. Check for broken internal links

### Common Issues

- **Missing files**: Referenced pages that don't exist
- **Broken links**: Links to non-existent sections or files
- **Syntax errors**: Invalid Markdown or YAML syntax

### Getting Help

- Check the [MkDocs documentation](https://www.mkdocs.org/)
- Review [Material theme docs](https://squidfunk.github.io/mkdocs-material/)
- Ask in project discussions or issues

## Best Practices

1. **Keep it simple**: Use clear, concise language
2. **Organize content**: Use appropriate directory structure
3. **Link internally**: Reference other documentation pages
4. **Update navigation**: Keep `mkdocs.yml` nav structure current
5. **Test locally**: Always build and serve locally before committing
6. **Check CI**: Ensure documentation builds pass in CI/CD
