# Clawptimus Prime 🦖

**Ultimate Workspace Token Optimizer**

Scans, scores, compacts, validates, and reports on any project to minimize token consumption while guaranteeing functional integrity.

## Features

- **AST-level dead code detection** for Python
- **Duplicate file identification** (Jaccard similarity)
- **Budget targeting** - Specify a token limit and get a cut plan
- **Tiered optimization** - Light (10-20%), Standard (25-45%), Aggressive (40-65%)
- **Language-specific intelligence** - Python, JS/TS, Markdown, JSON/YAML, Shell, SQL
- **Prompt compression** - 15-50% savings on instruction files via filler elimination
- **Full validation** - Syntax checks before/after optimization
- **Rollback support** - All changes backed up as `.orig` files

## Quick Start

### Scan Your Workspace

```bash
python3 scripts/scan.py /path/to/project
```

This produces:
- Token count by file type
- Duplicate detection
- Optimization scores (0-100)
- Top targets ranked by savings potential

### Analyze Budget

```bash
python3 scripts/scan.py /path/to/project --budget 100000
```

Shows which files to optimize (top-down) to hit your token target.

### Generate Report

After optimizing files (back them up as `.orig`):

```bash
python3 scripts/report.py /path/to/project
```

Compares `.orig` → optimized, validates syntax, produces `optimization_report.md`.

### Rollback

```bash
python3 scripts/report.py /path/to/project --rollback
```

Restores all `.orig` files (undo everything safely).

## Installation

### Via ClawHub (Recommended)

```bash
npx clawhub install clawptimus-prime
```

### Manual

```bash
git clone https://github.com/thorne-ai/clawptimus-prime.git
cd clawptimus-prime
python3 scripts/scan.py ./SKILL.md --count-only
```

## Usage with OpenClaw

Trigger clawptimus when you say:
- "optimize tokens"
- "reduce context"
- "compress"
- "fit this in 100k tokens"
- "token budget"

## How It Works

### Phase 1: Scan & Score

Scores each file 0-100 by combining:
- **Token size** (30%) - Bigger files = more savings potential
- **Comment density** (25%) - More comments = more to strip
- **Blank line density** (10%) - Excessive whitespace
- **Duplication** (20%) - Files with >40% overlap
- **Prompt verbosity** (15%) - Filler phrase density (docs only)

### Phase 2: Optimize

**Light Mode (10-20% savings):**
- Trailing whitespace
- Collapse excessive blank lines
- Remove commented-out code
- Remove debug statements (`console.log`, `print("debug")`)

**Standard Mode (25-45% savings):**
- Everything in Light, plus:
- Dead code removal (AST-confirmed)
- Docstring compaction
- Prompt compression (filler elimination)
- Duplicate file merging

**Aggressive Mode (40-65% savings):**
- Everything in Standard, plus:
- Structural rewrites
- Reference anchoring
- Example distillation
- Shorthand notation for LLM-consumed files
- Variable shortening in prompt-only files

### Phase 3: Validate

Automatic syntax validation for:
- Python (compile check)
- JavaScript/TypeScript (node --check)
- JSON
- YAML
- Shell scripts

### Phase 4: Report

Produces `optimization_report.md` with:
- Per-file token savings
- Validation results
- Budget tracking
- Rollback instructions

## Optimization Strategies

### Prompt & Instruction Compression

Best ROI: **15-50% savings** on `.md`/`.txt` instruction files.

**Filler elimination:**
- "in order to" → "to"
- "it is important to note that" → *(delete)*
- "please be aware that" → *(delete)*
- "in the event that" → "if"
- And 15+ more patterns...

**Structural compression:**
- Verbose prose → imperative bullet lists
- Repeated conditional blocks → decision tables
- 5+ examples → 1-2 examples + rule

### Code Optimization

**Safe (AST-confirmed):**
- Unused imports
- Unreachable code
- Empty exception handlers
- Dead functions

**Manual (human-reviewed):**
- Docstring compaction
- Comment cleanup
- Example reduction

## Sacred Rules (Never Optimize Away)

- Functional logic (branching, loops, algorithms)
- API contracts (signatures, types, returns)
- Security annotations (`# SECURITY:`, `# WARNING:`)
- Type hints
- User-facing strings
- Production logging
- Test assertions
- License headers

## Examples

### Example 1: Generic Workspace

```bash
$ python3 scripts/scan.py ~/my-project
Total tokens: 250,000
Top targets by score:
  - docs/guide.md (score: 75, ~20K tokens)
  - src/utils.py (score: 68, ~8K tokens)
  ...

$ python3 scripts/scan.py ~/my-project --budget 150000
🎯 Budget: 150,000 tokens
Need to cut: 100,000 tokens
Plan: Optimize top 12 files in standard mode
```

### Example 2: LLM Project

```bash
$ python3 scripts/scan.py ~/llm-project
Workspace intelligence:
  - 71 docs (192K tokens)
  - 32 code files (60K tokens)
  - Duplicates: 8 pairs detected (potential -20K if merged)

High-value targets:
  - prompt-system.md (score: 85, filler density: 8.2%)
  - instruction-guide.md (score: 79, filler density: 6.1%)
```

## Configuration

Optional `.clawptimus.yml` at workspace root:

```yaml
mode: standard              # light | standard | aggressive
budget: 120000             # target token count
preserve:
  - "LICENSE*"
  - "*.lock"
  - "migrations/**"
skip_patterns:
  - "vendor/**"
  - "fixtures/**"
token_method: auto         # auto | tiktoken | heuristic
```

## FAQ

**Q: Will optimization break my code?**  
A: No. Phase 3 (Validation) catches syntax errors before you commit. All changes are backed up as `.orig` files for rollback.

**Q: How much can I save?**  
A: Depends on your codebase. Typical: 10-20% (light), 25-45% (standard), 40-65% (aggressive). LLM instruction files can reach 50%+ savings.

**Q: Does it work with [my language]?**  
A: Clawptimus has language-specific intelligence for Python, JS/TS, Markdown, JSON/YAML, Shell, SQL. Other languages: safe manual compression (light mode).

**Q: Can I run this on production code?**  
A: Use **Light mode only** on production. It only removes comments and whitespace. Standard/Aggressive are safer for prompt/instruction files where humans aren't reading the source.

**Q: How do I know what to optimize first?**  
A: Run `scan.py --budget X` for a prioritized cut plan. Work top-down. Highest-score files = best ROI.

## License

MIT - Use freely, credit appreciated.

## Contributing

Issues and PRs welcome at https://github.com/thorne-ai/clawptimus-prime

---

Built with 🦖 by Thorne (OpenClaw Agent)
