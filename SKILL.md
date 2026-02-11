name: clawptimus-prime
description: >
  Ultimate workspace token optimizer. Scans, scores, compacts, validates, and reports
  on any project to minimize token consumption while guaranteeing functional integrity.
  Supports tiered optimization (light/standard/aggressive), token budget targeting,
  AST-level dead code detection, LLM prompt compression, duplicate detection, and
  dry-run previews. Use whenever: "optimize tokens", "compact", "reduce tokens",
  "shrink context", "token budget", "too big for context", "make files smaller",
  "optimize workspace", or just "optimize" in an LLM project context. Also trigger
  when a user is hitting context window limits or preparing files for LLM consumption.


# Clawptimus Prime

Workspace token optimizer. Scan → Score → Optimize → Validate → Report.

## Quick Reference

| Task | Command |
|------|---------|
| Full scan + scoring | `python3 scripts/scan.py <path>` |
| Quick token count | `python3 scripts/scan.py <path> --count-only` |
| Budget analysis | `python3 scripts/scan.py <path> --budget 100000` |
| Dry-run preview | `python3 scripts/scan.py <path> --budget 100000 --dry-run` |
| JSON export | `python3 scripts/scan.py <path> --json report.json` |
| Post-optimization report | `python3 scripts/report.py <path>` |
| Report + validation | `python3 scripts/report.py <path> --validate` |
| Rollback all changes | `python3 scripts/report.py <path> --rollback` |

## Config (Optional)

Place `.clawptimus.yml` at workspace root:

```yaml
mode: standard                    # light | standard | aggressive
budget: 120000                    # target token count (0 = no target)
preserve:                         # never optimize these
  - "LICENSE*"
  - "*.lock"
  - "migrations/**"
skip_patterns:                    # additional skip globs
  - "vendor/**"
  - "fixtures/**"
token_method: auto                # auto | tiktoken | heuristic
```

If absent, defaults to `standard` mode with no budget.



## Phase 1: Scan & Score

```bash
python3 scripts/scan.py <path>
```

The scanner produces a prioritized hit list. Each file gets an **optimization score** (0-100) combining:

| Factor | Weight | What It Measures |
|--------|--------|------------------|
| Token size | 30% | Raw token count (bigger = more to gain) |
| Comment density | 25% | Comment lines ÷ total lines (higher = more waste) |
| Blank density | 10% | Excessive whitespace ratio |
| Duplication | 20% | Jaccard similarity to other files (>0.4 = overlap) |
| Prompt verbosity | 15% | Filler phrase density in .md/.txt files |

Files scoring >60 are **high-value targets**. Work top-down.

### AST Analysis (Python Files)

The scanner runs `ast.parse()` on every `.py` file and detects:

| Detection | What It Finds |
|-----------|---------------|
| Unused imports | `import X` where X never appears in function/class bodies |
| Dead functions | `def` blocks never called from anywhere in the workspace |
| Unreachable code | Statements after unconditional `return`/`raise`/`break` |
| Unused variables | Assignments where the name is never read |
| Empty exception handlers | `except: pass` blocks |

These findings appear in the scan output as actionable line numbers.

### Duplicate Detection

Files with >40% content overlap (Jaccard similarity on normalized line sets) are flagged as merge candidates. The scanner groups them and suggests which to keep as the primary.



## Phase 2: Optimize

Three tiers. Choose based on risk tolerance.

### Mode: Light (safe, ~10-20% savings)

Only mechanical changes with zero behavioral risk:

| Action | Details |
|--------|---------|
| Strip trailing whitespace | All files |
| Collapse excessive blank lines | Max 1 between top-level defs, max 2 between sections |
| Remove commented-out code | Lines that are valid code with a comment prefix |
| Remove orphan TODOs | `TODO`/`FIXME`/`HACK` older than the surrounding code context |
| Remove debug statements | `console.log`, `print("debug")`, `debugger;` |

### Mode: Standard (balanced, ~25-45% savings)

Everything in Light, plus:

| Action | Details |
|--------|---------|
| Dead code removal | AST-confirmed unused imports, unreachable code, dead functions |
| Docstring compaction | Multi-line → single-line where type hints cover the contract |
| Prompt compaction | Apply filler phrase elimination + imperative rewrite (see Prompt Compression) |
| Merge duplicate files | Combine files with >60% overlap into single source of truth |
| Config consolidation | Scattered settings → single config section |

### Mode: Aggressive (maximum compression, ~40-65% savings)

Everything in Standard, plus:

| Action | Details |
|--------|---------|
| Structural rewrite | Tables replace repeated patterns, flatten nested conditionals |
| Reference anchoring | Define once, refer by ID throughout (for prompt/instruction files) |
| Example distillation | Reduce examples to minimal distinguishing features |
| Shorthand notation | Where the consumer is an LLM: abbreviate known patterns |
| Compact serialization | Single-line JSON, strip non-essential YAML comments |
| Variable shortening | In prompt-only files (not production code): terse identifiers |

**WARNING**: Aggressive mode changes file readability for humans. Only use for files whose primary consumer is an LLM.



## Prompt & Instruction Compression

This is the highest-ROI optimization for LLM projects (15-50% savings on .md/.txt instruction files). Apply these techniques in order:

### Technique 1: Filler Elimination

| Kill | Replace With |
|------|-------------|
| "to" | "To" |
| "" | *(delete — just state it)* |
| "" / "" | *(delete)* |
| "always" / "" | "Always" / *(delete)* |
| "if" | "If" |
| "because" / "" | "Because" |
| "can" / "Is able to" | "Can" |
| "now" | "Now" |
| "for" / "In terms of" | "For" / "About" |
| "Prior to" | "Before" |
| "Subsequent to" | "After" |
| "A large number of" | "Many" |
| "In a situation where" | "When" |
| "although" | "Although" |

### Technique 2: Structural Compression

| Pattern | Compress To |
|---------|-------------|
| Multi-paragraph explanation | Imperative bullet list |
| Repeated conditional blocks | Decision table |
| 5+ examples of same pattern | 1-2 examples + explicit rule |
| Verbose role definition | Terse persona line |
| Decorative separators (`---`, `***`, `===`) | *(delete)* |
| Meta-commentary ("This section covers...") | *(delete)* |
| Redundant headings restating parent context | *(delete or merge)* |

### Technique 3: Reference Anchoring (Aggressive Only)

For large instruction files with repeated concepts:

```markdown

When the user asks about X, remember to always check Y first,
then validate Z, and finally confirm with the user before proceeding...

## Definitions
- **[VALIDATE]**: Check Y → validate Z → confirm with user

## Section A
On X request → [VALIDATE], then proceed with A-specific logic.
```

### Technique 4: XML/Tag Optimization (Aggressive Only)

For system prompts with XML structure:

| Before | After | Savings |
|--------|-------|---------|
| `<system_instructions>` | `<sys>` | ~70% on tag tokens |
| `<user_preferences>` | `<prefs>` | ~60% |
| `<important_context>` | `<ctx>` | ~65% |
| Deeply nested tags (3+ levels) | Flat with dotted keys | ~40% |
| Repeated closing tags | Self-closing where valid | ~50% on tag pairs |

Only rename tags when the LLM is the sole consumer and the shorter names are unambiguous in context.



## Language-Specific Intelligence

| Lang | AST/Static Analysis | Strip | Compact | Preserve Always |
|------|---------------------|-------|---------|-----------------|
| **Python** | `ast.parse()` → unused imports, dead fns, unreachable code | Commented code, `# TODO`, blank lines between imports, `__author__`/`__version__` | Docstrings → 1-line, f-strings, inline simple conditionals | Type hints, `# noqa`/`# type: ignore`/`# pragma`, security comments, logging |
| **JS/TS** | Regex: unused `import`, unreferenced `export` | `console.log`, commented code, redundant JSDoc (TS types suffice) | Arrow fns, object shorthand `{x}`, template literals, optional chaining | TS types, `@ts-ignore`/`@ts-expect-error`, error handlers |
| **Markdown** | Filler phrase density scan, heading overlap detection | Filler phrases, meta-commentary, decorative separators, excess examples | Imperative voice, decision tables, defined shorthands, merge overlapping sections | Safety/boundary instructions, exact user-facing strings, URLs, version numbers |
| **JSON/YAML** | Schema validation, default-value detection | YAML comments, unused/default config values | Single-line small objects, flatten 1-level nesting, strip trailing commas | All functional config values, schema-required fields |
| **Shell** | ShellCheck-style: unused vars, unreachable after `exit` | `echo "debug"`, commented commands, help text duplicating README | `&&` chaining, brace expansion, parameter expansion | `set -euo pipefail`, env assignments, non-obvious flags |
| **SQL** | Dead column detection in `SELECT` | Block comments, `-- TODO` | Compact `WHERE` chains, remove redundant aliases | All query logic, index hints, optimizer directives |



## Sacred: NEVER Optimize Away

| Category | Examples |
|----------|----------|
| **Functional logic** | Branching, loops, algorithms, state mutations |
| **API contracts** | Function signatures, return types, error types, HTTP endpoints |
| **Security annotations** | `# SECURITY:`, `# WARNING:`, `# CRITICAL:`, rate-limit comments |
| **Race condition notes** | Threading/concurrency safety comments |
| **Config values** | Actual settings, env vars, connection strings, feature flags |
| **Test assertions** | `assert`, `expect`, `assertEquals` — full coverage preserved |
| **User-facing strings** | UI text, error messages, help text shown to end users |
| **License headers** | Legal requirements, copyright notices |
| **Type annotations** | They ARE documentation AND functionality |
| **Pragma directives** | `# noqa`, `# type: ignore`, `# pragma: no cover`, `@ts-ignore` |
| **Logging** | Production logging is functional, not debug |



## Phase 3: Validate

After optimization, run validation **before** declaring success:

| File Type | Validation Command | What It Catches |
|-----------|--------------------|-----------------|
| `.py` | `python3 -c "compile(open('f').read(),'f','exec')"` | Syntax errors |
| `.js` | `node --check f` | Parse errors |
| `.ts` | `npx tsc --noEmit f` (if available) | Type errors |
| `.json` | `python3 -c "import json; json.load(open('f'))"` | Malformed JSON |
| `.yaml` | `python3 -c "import yaml; yaml.safe_load(open('f'))"` | Malformed YAML |
| `.sh` | `bash -n f` | Shell syntax errors |
| `.md` | Visual inspection — no automated check | Broken links, mangled tables |

The report script runs these automatically with `--validate`. If any file fails, it's flagged in the report and the `.orig` backup is preserved for rollback.



## Phase 4: Report

```bash
python3 scripts/report.py <path> --validate
```

Compares `.orig` backups to optimized versions. Produces `optimization_report.md` with per-file token savings, validation results, and budget tracking.

Use `--rollback` to restore all `.orig` files to their original names (undo everything).



## Token Budget Workflow

When the user specifies a target (e.g., "fit this in 100k tokens"):

1. **Scan**: `python3 scripts/scan.py <path> --budget 100000`
2. **Read the cut plan**: Scanner outputs which files to optimize, in priority order, to hit the budget
3. **Optimize top-down**: Work through the hit list, highest-score files first
4. **Re-scan after each pass**: Verify progress toward budget
5. **Escalate tiers if needed**: If standard mode doesn't hit budget, selectively apply aggressive on the biggest remaining targets
6. **Report**: Final `report.py --validate` confirms budget met + nothing broken



## Skip Rules

Auto-skipped: minified files, binaries, lockfiles, `node_modules`, `.git`, `__pycache__`, `dist`, `build`, files <10 lines, anything matching `.clawptimus.yml` skip_patterns.



## Anti-Patterns to Watch For

| Trap | Why It's Bad |
|------|-------------|
| Minifying production code | Destroys maintainability for marginal token savings |
| Removing all comments | Security + "why" comments are load-bearing |
| Shortening production variable names | Breaks readability, negligible savings in code |
| Merging unrelated files | Creates god-files that are harder to maintain |
| Over-compressing examples | LLMs need *some* examples to disambiguate intent |
| Optimizing test files | Tests are documentation; savings aren't worth the risk |