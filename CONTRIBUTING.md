# Contributing to ViralOS

Thank you for your interest in contributing! This document covers the development workflow, code standards, and PR guidelines.

---

## Getting Started

1. **Fork** the repository on GitHub
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/your-username/Competitor_Analysis.git
   cd Competitor_Analysis
   ```
3. Set up both services following the [Quick Start guide](README.md#quick-start)
4. Create a feature branch:
   ```bash
   git checkout -b feat/your-feature-name
   ```

---

## Development Workflow

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux

pip install -r requirements.txt
python -c "import nltk; nltk.download('vader_lexicon')"
cp .env.example .env           # fill in credentials
uvicorn app.main:app --reload
```

Run checks before committing:
```bash
ruff check app                  # lint
ruff format app                 # format
pytest -v                       # tests
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Run checks:
```bash
npm run typecheck               # TypeScript
npm run build                   # production build
```

---

## Code Standards

### Python
- **Formatter / Linter:** `ruff` (configured in `pyproject.toml`)
- **Style:** follow existing patterns (async-first, dependency injection, repository pattern)
- **Type hints:** required for all public functions
- **Docstrings:** only for non-obvious logic; prefer self-documenting code
- **Tests:** pytest for new services or analysis modules

### TypeScript / React
- **Strict mode:** enabled in `tsconfig.json`
- **Components:** functional only; no class components
- **State:** TanStack Query for server state; React context for auth
- **Styling:** Tailwind utility classes; no inline styles except dynamic values
- **No hardcoded strings:** use `lib/constants.ts`

---

## Commit Message Convention

Format: `type(scope): short description`

| Type | When to use |
|------|-------------|
| `feat` | New feature or page |
| `fix` | Bug fix |
| `refactor` | Code restructure (no behavior change) |
| `docs` | Documentation only |
| `test` | Add or fix tests |
| `chore` | Build, deps, config changes |
| `perf` | Performance improvement |

Examples:
```
feat(viral): add hook similarity scoring
fix(pipeline): handle empty comment arrays
docs(readme): update deployment steps
chore(deps): upgrade TanStack Query to v5
```

---

## Pull Request Guidelines

- **One concern per PR** — keep scope focused
- **Reference an issue** if one exists: `Closes #42`
- **Tests required** for new backend services
- **TypeScript types** required for new API responses
- **No new `.env` values** without updating `.env.example`
- **No hardcoded credentials** — will be rejected immediately

The CI pipeline must pass:
- `ruff check` (Python lint)
- `pytest` (backend tests)
- `npm run typecheck` (TypeScript)
- `npm run build` (frontend build)

---

## Reporting Issues

Use GitHub Issues with:
- Steps to reproduce
- Expected vs actual behavior
- Environment (OS, Python version, Node version)
- Relevant logs (redact credentials)

---

## License

By contributing, you agree your contributions are licensed under the MIT License.
