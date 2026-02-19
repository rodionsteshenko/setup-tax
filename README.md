# setup-tax

**How much of your repo is boilerplate vs. actual product?**

```
  setup-tax v0.1.0
  Analyzing: my-saas-app/
  4,218 files • 89,432 lines of code

  ⚙️ Config / Tooling          ████████░░░░░░░░░░░░░░░░░░░░░░  26.3%  (23,521 lines, 47 files)
  🧪 Tests                     ██████░░░░░░░░░░░░░░░░░░░░░░░░  19.8%  (17,708 lines, 312 files)
  🗄️ Database / Migrations      ███░░░░░░░░░░░░░░░░░░░░░░░░░░░   8.2%  ( 7,333 lines, 89 files)
  🔄 CI/CD                     ██░░░░░░░░░░░░░░░░░░░░░░░░░░░░   4.1%  ( 3,667 lines, 12 files)
  🐳 Docker / Infra            █░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   2.8%  ( 2,503 lines, 8 files)
  🔐 Auth / Security           █░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   1.9%  ( 1,699 lines, 14 files)
  📝 Docs                      █░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   1.4%  ( 1,252 lines, 6 files)
  🚀 Feature Code              ██████████░░░░░░░░░░░░░░░░░░░░  35.5%  (31,749 lines, 3,730 files)

  ──────────────────────────────────────────────────────────────

  Setup Tax: 65% infrastructure / 35% feature code
  🏗️  Heavy setup tax — you're building more scaffolding than product
```

## Install

```bash
# No dependencies — just Python 3.7+
curl -o setup-tax https://raw.githubusercontent.com/rodionsteshenko/setup-tax/main/setup_tax.py
chmod +x setup-tax

# Or clone
git clone https://github.com/rodionsteshenko/setup-tax.git
cd setup-tax
python3 setup_tax.py /path/to/your/repo
```

## Usage

```bash
# Analyze current directory
setup-tax .

# Analyze a specific repo
setup-tax ~/projects/my-app

# JSON output (pipe to jq, dashboards, etc.)
setup-tax . --json

# See example files per category
setup-tax . --verbose

# Ignore certain paths
setup-tax . --ignore generated --ignore vendor
```

## Categories

| Emoji | Category | What it catches |
|-------|----------|----------------|
| ⚙️ | Config / Tooling | ESLint, Prettier, TypeScript, bundler configs, lock files, package managers |
| 🔄 | CI/CD | GitHub Actions, GitLab CI, Jenkins, deploy configs |
| 🐳 | Docker / Infra | Dockerfiles, Terraform, Kubernetes, nginx configs |
| 🔐 | Auth / Security | Authentication, OAuth, JWT, permissions |
| 🗄️ | Database / Migrations | Prisma, migrations, seeds, ORM configs |
| 🧪 | Tests | Test files, test configs, e2e, fixtures |
| 📝 | Docs | READMEs, changelogs, licenses, doc folders |
| 🚀 | Feature Code | Everything else — your actual product |

## How it works

No AI, no API calls, no dependencies. Pure heuristics:

1. Walks the file tree (skips `node_modules`, `.git`, binaries, etc.)
2. Categorizes each file by directory name, filename, extension, and path patterns
3. Counts non-empty lines per category
4. Reports the ratio

It's intentionally simple. The categories won't be perfect for every repo, but they're surprisingly accurate for most. The point isn't precision — it's the "oh wow, really?" moment when you see the breakdown.

## Philosophy

> "80% of dev time is infrastructure setup, not features"

Every modern project starts with: package manager config, linter config, formatter config, TypeScript config, bundler config, Docker config, CI config, test config, env files, database migrations...

Before you write a single line of business logic, you've already got 20+ config files. `setup-tax` quantifies this so you can:

- **See the ratio** — is your repo mostly scaffolding?
- **Compare projects** — which framework has less overhead?
- **Make decisions** — is it time to simplify?

## License

MIT
