#!/usr/bin/env python3
"""setup-tax: How much of your repo is boilerplate vs. actual product?

Analyzes a repository and estimates the "setup tax" — the percentage of code
that's commodity infrastructure (auth, CI, config, Docker, etc.) versus
unique business logic.

Usage:
    setup-tax [path] [--json] [--verbose] [--ignore PATTERN]
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

__version__ = "0.1.0"

# Category definitions: (category_name, description, file_patterns, dir_patterns, content_patterns)
CATEGORIES = {
    "ci_cd": {
        "label": "CI/CD",
        "emoji": "🔄",
        "dirs": {".github", ".circleci", ".gitlab-ci", ".jenkins", ".buildkite", ".travis"},
        "files": {
            "Jenkinsfile", ".travis.yml", ".gitlab-ci.yml", "azure-pipelines.yml",
            "bitbucket-pipelines.yml", "cloudbuild.yaml", "buildspec.yml",
            "appveyor.yml", ".drone.yml", "Procfile", "render.yaml",
            "fly.toml", "railway.json", "vercel.json", "netlify.toml",
        },
        "extensions": set(),
        "path_contains": {"workflow", "pipeline"},
    },
    "docker_infra": {
        "label": "Docker / Infra",
        "emoji": "🐳",
        "dirs": {"terraform", "pulumi", "cdk", "ansible", "helm", "k8s", "kubernetes", "charts"},
        "files": {
            "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
            "docker-compose.override.yml", ".dockerignore",
            "Vagrantfile", "nginx.conf", "Caddyfile",
        },
        "extensions": {".tf", ".tfvars", ".hcl"},
        "path_contains": set(),
    },
    "config": {
        "label": "Config / Tooling",
        "emoji": "⚙️",
        "dirs": {".vscode", ".idea", ".husky", ".devcontainer"},
        "files": {
            ".gitignore", ".gitattributes", ".editorconfig", ".prettierrc",
            ".prettierrc.json", ".prettierrc.yml", ".prettierignore",
            ".eslintrc", ".eslintrc.js", ".eslintrc.json", ".eslintrc.yml",
            ".eslintignore", "eslint.config.js", "eslint.config.mjs",
            ".stylelintrc", ".babelrc", "babel.config.js", "babel.config.json",
            "tsconfig.json", "tsconfig.build.json", "tsconfig.node.json",
            "jsconfig.json", "webpack.config.js", "webpack.config.ts",
            "rollup.config.js", "rollup.config.mjs", "vite.config.js",
            "vite.config.ts", "vite.config.mjs", "esbuild.config.js",
            "tailwind.config.js", "tailwind.config.ts", "postcss.config.js",
            "postcss.config.mjs", "next.config.js", "next.config.mjs",
            "nuxt.config.ts", "svelte.config.js", "astro.config.mjs",
            "remix.config.js", ".swcrc", "turbo.json", "nx.json",
            "lerna.json", ".npmrc", ".yarnrc", ".yarnrc.yml", ".nvmrc",
            ".node-version", ".python-version", ".ruby-version", ".tool-versions",
            "pyproject.toml", "setup.py", "setup.cfg", "MANIFEST.in",
            "Cargo.toml", "Cargo.lock", "go.mod", "go.sum",
            "Gemfile", "Gemfile.lock", "composer.json", "composer.lock",
            "build.gradle", "build.gradle.kts", "settings.gradle",
            "pom.xml", "Makefile", "CMakeLists.txt", "meson.build",
            "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
            "bun.lockb", "requirements.txt", "Pipfile", "Pipfile.lock",
            "poetry.lock", "uv.lock", ".flake8", "mypy.ini", ".mypy.ini",
            "ruff.toml", ".ruff.toml", "pyrightconfig.json",
            "biome.json", "deno.json", "deno.jsonc",
        },
        "extensions": set(),
        "path_contains": set(),
    },
    "auth": {
        "label": "Auth / Security",
        "emoji": "🔐",
        "dirs": set(),
        "files": set(),
        "extensions": set(),
        "path_contains": {"auth", "oauth", "saml", "jwt", "passport", "security", "permissions"},
    },
    "database": {
        "label": "Database / Migrations",
        "emoji": "🗄️",
        "dirs": {"migrations", "migrate", "seeds", "seeders", "fixtures", "prisma", "drizzle"},
        "files": {
            "schema.prisma", "drizzle.config.ts", "knexfile.js",
            "ormconfig.json", "ormconfig.ts", "typeorm.config.ts",
            "alembic.ini", "sequelizerc", ".sequelizerc",
        },
        "extensions": set(),
        "path_contains": {"migration", "schema", "seed"},
    },
    "tests": {
        "label": "Tests",
        "emoji": "🧪",
        "dirs": {"test", "tests", "__tests__", "spec", "specs", "e2e", "cypress", "playwright"},
        "files": {
            "jest.config.js", "jest.config.ts", "jest.config.mjs",
            "vitest.config.ts", "vitest.config.js", "vitest.config.mjs",
            "pytest.ini", "conftest.py", ".pytest.ini", "tox.ini",
            "cypress.config.js", "cypress.config.ts",
            "playwright.config.ts", "playwright.config.js",
            "karma.conf.js", ".mocharc.yml", ".nycrc",
        },
        "extensions": set(),
        "path_contains": {"test", "spec", "__test__", "__spec__"},
    },
    "docs": {
        "label": "Docs",
        "emoji": "📝",
        "dirs": {"docs", "doc", "documentation", "wiki"},
        "files": {
            "README.md", "README.rst", "README.txt", "README",
            "CHANGELOG.md", "CHANGELOG", "CHANGES.md", "HISTORY.md",
            "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md",
            "LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE",
        },
        "extensions": set(),
        "path_contains": set(),
    },
    "feature": {
        "label": "Feature Code",
        "emoji": "🚀",
        "dirs": set(),
        "files": set(),
        "extensions": set(),
        "path_contains": set(),
    },
}

# Directories to always skip
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".next", ".nuxt", ".svelte-kit",
    "dist", "build", "out", "target", ".cache", ".parcel-cache",
    "vendor", "venv", ".venv", "env", ".env", ".tox",
    "coverage", ".nyc_output", "htmlcov",
    ".terraform", ".serverless",
    "eggs", "*.egg-info",
}

# Binary/generated extensions to skip
SKIP_EXTENSIONS = {
    ".pyc", ".pyo", ".so", ".dylib", ".dll", ".exe", ".bin",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp3", ".mp4", ".wav", ".avi", ".mov",
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".min.js", ".min.css", ".map",
    ".lock",  # lock files counted by name, not extension
}

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs",
    ".go", ".rs", ".rb", ".java", ".kt", ".kts", ".scala",
    ".c", ".cpp", ".cc", ".h", ".hpp", ".cs", ".fs",
    ".swift", ".m", ".mm", ".dart", ".lua", ".zig",
    ".php", ".ex", ".exs", ".erl", ".hs", ".ml", ".mli",
    ".vue", ".svelte", ".astro",
    ".css", ".scss", ".sass", ".less", ".styl",
    ".html", ".htm", ".ejs", ".hbs", ".pug", ".jade",
    ".sql", ".graphql", ".gql", ".proto",
    ".sh", ".bash", ".zsh", ".fish", ".ps1",
    ".yaml", ".yml", ".toml", ".json", ".xml", ".ini", ".cfg", ".conf",
    ".md", ".rst", ".txt",
    ".env", ".env.example", ".env.local",
}


def count_lines(filepath):
    """Count non-empty lines in a file."""
    try:
        with open(filepath, "r", errors="replace") as f:
            return sum(1 for line in f if line.strip())
    except (IOError, UnicodeDecodeError):
        return 0


def categorize_file(rel_path, parts):
    """Determine which category a file belongs to."""
    filename = parts[-1]
    ext = Path(filename).suffix.lower()
    rel_lower = rel_path.lower()

    # Check each category (except feature, which is the fallback)
    for cat_name, cat in CATEGORIES.items():
        if cat_name == "feature":
            continue

        # Dir match
        if any(d in parts for d in cat["dirs"]):
            return cat_name

        # Exact filename match
        if filename in cat["files"]:
            return cat_name

        # Extension match
        if ext in cat["extensions"]:
            return cat_name

        # Path substring match
        if cat["path_contains"]:
            for pattern in cat["path_contains"]:
                if pattern in rel_lower:
                    return cat_name

    # Test file heuristic (*.test.js, *_test.py, etc.)
    stem = Path(filename).stem.lower()
    if stem.endswith(("_test", ".test", "_spec", ".spec", "_tests", "_specs")):
        return "tests"
    if stem.startswith("test_"):
        return "tests"

    return "feature"


def scan_repo(root, ignore_patterns=None):
    """Walk the repo and categorize every file."""
    root = Path(root).resolve()
    results = defaultdict(lambda: {"files": 0, "lines": 0, "examples": []})
    total_files = 0
    total_lines = 0
    ignore_patterns = ignore_patterns or []

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune skipped directories
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and not d.startswith(".")
            or d in {".github", ".circleci", ".gitlab-ci", ".husky", ".devcontainer", ".vscode", ".idea"}
        ]

        for filename in filenames:
            filepath = Path(dirpath) / filename
            rel_path = str(filepath.relative_to(root))
            ext = Path(filename).suffix.lower()

            # Skip binary/generated
            if ext in SKIP_EXTENSIONS:
                continue

            # Skip user-specified patterns
            if any(p in rel_path for p in ignore_patterns):
                continue

            parts = rel_path.split(os.sep)
            category = categorize_file(rel_path, parts)
            lines = count_lines(filepath)

            results[category]["files"] += 1
            results[category]["lines"] += lines
            if len(results[category]["examples"]) < 3:
                results[category]["examples"].append(rel_path)

            total_files += 1
            total_lines += lines

    return results, total_files, total_lines


def render_bar(pct, width=30):
    """Render a simple bar chart."""
    filled = int(pct / 100 * width)
    return "█" * filled + "░" * (width - filled)


def render_report(results, total_files, total_lines, repo_path, as_json=False, verbose=False):
    """Render the analysis report."""
    if as_json:
        output = {
            "repo": str(repo_path),
            "total_files": total_files,
            "total_lines": total_lines,
            "categories": {},
        }
        for cat_name in CATEGORIES:
            data = results.get(cat_name, {"files": 0, "lines": 0, "examples": []})
            pct = (data["lines"] / total_lines * 100) if total_lines else 0
            output["categories"][cat_name] = {
                "label": CATEGORIES[cat_name]["label"],
                "files": data["files"],
                "lines": data["lines"],
                "percent": round(pct, 1),
                "examples": data["examples"],
            }
        feature_pct = output["categories"].get("feature", {}).get("percent", 0)
        output["setup_tax"] = round(100 - feature_pct, 1)
        print(json.dumps(output, indent=2))
        return

    # Header
    repo_name = Path(repo_path).name
    print(f"\n  setup-tax v{__version__}")
    print(f"  Analyzing: {repo_name}/")
    print(f"  {total_files} files • {total_lines:,} lines of code\n")

    # Sort categories by line count (descending), feature last
    sorted_cats = sorted(
        CATEGORIES.keys(),
        key=lambda c: (c == "feature", -results.get(c, {}).get("lines", 0)),
    )

    # Calculate setup tax
    feature_lines = results.get("feature", {}).get("lines", 0)
    setup_lines = total_lines - feature_lines
    setup_pct = (setup_lines / total_lines * 100) if total_lines else 0

    # Category breakdown
    for cat_name in sorted_cats:
        cat = CATEGORIES[cat_name]
        data = results.get(cat_name, {"files": 0, "lines": 0, "examples": []})
        if data["files"] == 0:
            continue

        pct = (data["lines"] / total_lines * 100) if total_lines else 0
        bar = render_bar(pct)
        print(f"  {cat['emoji']} {cat['label']:<22} {bar} {pct:5.1f}%  ({data['lines']:>6,} lines, {data['files']} files)")

        if verbose and data["examples"]:
            for ex in data["examples"]:
                print(f"     └─ {ex}")

    # Summary
    print(f"\n  {'─' * 62}")

    if setup_pct >= 60:
        verdict = "🏗️  Heavy setup tax — you're building more scaffolding than product"
        color = "high"
    elif setup_pct >= 40:
        verdict = "⚖️  Moderate setup tax — pretty typical for a production app"
        color = "mid"
    elif setup_pct >= 20:
        verdict = "🎯 Low setup tax — most of your code is actual product"
        color = "low"
    else:
        verdict = "🚀 Minimal setup tax — lean and mean"
        color = "minimal"

    print(f"\n  Setup Tax: {setup_pct:.0f}% infrastructure / {100-setup_pct:.0f}% feature code")
    print(f"  {verdict}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Analyze the 'setup tax' of a repository",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  setup-tax .                    Analyze current directory
  setup-tax ~/projects/myapp     Analyze a specific repo
  setup-tax . --json             Machine-readable output
  setup-tax . --verbose          Show example files per category
  setup-tax . --ignore vendor    Skip paths containing 'vendor'
        """,
    )
    parser.add_argument("path", nargs="?", default=".", help="Path to repository (default: .)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show example files per category")
    parser.add_argument("--ignore", action="append", default=[], help="Ignore paths containing PATTERN")
    parser.add_argument("--version", action="version", version=f"setup-tax {__version__}")

    args = parser.parse_args()
    repo_path = Path(args.path).resolve()

    if not repo_path.is_dir():
        print(f"Error: {args.path} is not a directory", file=sys.stderr)
        sys.exit(1)

    results, total_files, total_lines = scan_repo(repo_path, args.ignore)

    if total_files == 0:
        print("No source files found.", file=sys.stderr)
        sys.exit(1)

    render_report(results, total_files, total_lines, repo_path, as_json=args.json, verbose=args.verbose)


if __name__ == "__main__":
    main()
