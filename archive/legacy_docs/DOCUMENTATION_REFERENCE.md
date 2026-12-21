# Documentation Quick Reference

Fast lookup for where to find answers about the tactics RPG.

---

## 🎯 By Question Type

### "What is locked and what can I change?"

→ **`GAME_DESIGN_DECISIONS.md`** — Section "Locked vs. Extensible Decisions"
- Read for: Campaign scope (5 chapters locked), class tree (120 locked), character roster (21 locked), elemental magic (6 locked)
- What you CAN change: Support conversations, maps, item balance, difficulty, QoL features

### "What story role does character X have?"

→ **`CHARACTER_STORY_ROLES.md`** — Lookup character in roster table
- Read for: Character categories (Core A, Major Optional B, Mechanical C), story arcs, family relationships
- Examples: Elena (Core), Kael (Major Optional), Victor (Core)

### "How do I add/modify Y?"

→ **`IMPLEMENTATION_GUIDE.md`** — See "Common Extension Tasks"
- Read for: Adding support conversations, adjusting stats, adding maps, implementing skills
- Step-by-step instructions for each task

### "What changed and why?"

→ **`PROGRESS_TRACKER.md`** — Item-by-item implementation notes
- Read for: What was done in Items #1–#10, why changes were made, impact of each change
- Executive summary at top; detailed notes for each item

### "What's the complete picture of this implementation?"

→ **`IMPLEMENTATION_COMPLETE.md`** — Comprehensive report
- Read for: All 10 items, files created/modified, test results, verification checklist, statistics

### "How do I get started right now?"

→ **`README.md`** — Quick start guide
- Read for: Installation, running tests, next steps, file structure overview

### "Tell me everything about the game design"

→ **`GAME_DESIGN_DECISIONS.md`** — Full 1600+ line reference
- Read for: Campaign scope (5 chapters why), character story roles (A/B/C categories), promotion tree (120 classes, 3 tiers), elemental magic (6 elements, team-cycle), artifacts, save versioning, what's locked vs extensible

### "How do I classify a new character?"

→ **`CHARACTER_STORY_ROLES.md`** — Design decisions section + examples
- Read for: Category A vs. B vs. C criteria, how Kael is intentionally minimal, how Cole/Senna pair works

---

## 📚 By Topic

### Campaign & Story

| Topic | File | Section |
|-------|------|---------|
| Campaign structure (5 chapters) | GAME_DESIGN_DECISIONS.md | Campaign Structure: 5 Chapters |
| Character story roles | CHARACTER_STORY_ROLES.md | Category A/B/C tables |
| Story beats & cutscenes | PROGRESS_TRACKER.md | Item #4 |
| Legendary artifacts | PROGRESS_TRACKER.md | Item #5 |
| What changed in story | PROGRESS_TRACKER.md | Items #1–#6 |

### Character & Roster

| Topic | File | Section |
|-------|------|---------|
| All 21 characters listed | CHARACTER_STORY_ROLES.md | Summary table |
| Character story arcs | CHARACTER_STORY_ROLES.md | Category A & B details |
| Why Kael is minimal | CHARACTER_STORY_ROLES.md | "Why Kael Has No Secret Thread" |
| How to add a character | IMPLEMENTATION_GUIDE.md | Don't (it's locked) |
| Adjust character stats | IMPLEMENTATION_GUIDE.md | Task 3 |

### Mechanics & Balance

| Topic | File | Section |
|-------|------|---------|
| 120-class promotion tree | GAME_DESIGN_DECISIONS.md | Promotion System |
| 6-element magic system | GAME_DESIGN_DECISIONS.md | Elemental Magic |
| Enemy vs. player naming | GAME_DESIGN_DECISIONS.md | Enemy Generic Naming |
| Class tree implementation | PROGRESS_TRACKER.md | Item #2 |
| Weapon triangle | (in python code) | weapons.py |
| Combat system | (in python code) | combat_updated.py |

### Content & Expansion

| Topic | File | Section |
|-------|------|---------|
| Add support conversations | IMPLEMENTATION_GUIDE.md | Task 1 |
| Add a new map | IMPLEMENTATION_GUIDE.md | Task 4 |
| Implement a skill | IMPLEMENTATION_GUIDE.md | Task 5 |
| Add a story scene | IMPLEMENTATION_GUIDE.md | Part 7 |
| Code style guidelines | IMPLEMENTATION_GUIDE.md | Part 5 |
| Testing checklist | IMPLEMENTATION_GUIDE.md | Part 6 |

### Setup & Environment

| Topic | File | Section |
|-------|------|---------|
| Install dependencies | requirements.txt | (run: pip install -r) |
| Python version required | requirements.txt | Top of file (3.10+) |
| Run tests | README.md | Quick Start section |
| Project structure | README.md | How to Use |

### Testing & Quality

| Topic | File | Section |
|-------|------|---------|
| Test suite overview | IMPLEMENTATION_COMPLETE.md | Test Results |
| Test coverage | PROGRESS_TRACKER.md | Item #8 |
| How to test changes | IMPLEMENTATION_GUIDE.md | Part 4 |
| What tests exist | tests/run_tests.py | (run to see) |

---

## 🔍 By Document

### `00_START_HERE.txt`
**Purpose:** Entry point for new contributors
**Read time:** 2 minutes
**Content:** Overview, what was done, quick start, file listing

**When to read:** First, always

---

### `README.md`
**Purpose:** Package overview and quick start guide
**Read time:** 5 minutes
**Content:** What's in the package, installation, running tests, next steps

**When to read:** Second, after START_HERE

---

### `IMPLEMENTATION_COMPLETE.md`
**Purpose:** Detailed report of all 10 items
**Read time:** 15 minutes
**Content:** Executive summary, implementation details for each item, files created/modified, statistics, verification

**When to read:** To understand what was done and why

---

### `PROGRESS_TRACKER.md`
**Purpose:** Item-by-item status and implementation notes
**Read time:** 10 minutes
**Content:** Status of items #1–#10, what was changed, impact of changes

**When to read:** To find details about a specific item

---

### `GAME_DESIGN_DECISIONS.md`
**Purpose:** Canonical design scope and locked decisions
**Read time:** 20 minutes (or reference as needed)
**Content:** What decisions are locked, why, what can change, rationale for design choices

**When to read:** When you need to know "is this decision locked?" or "can I change X?"

---

### `CHARACTER_STORY_ROLES.md`
**Purpose:** Classification of all 21 characters by narrative role
**Read time:** 10 minutes
**Content:** Category A/B/C tables, story arcs, family relationships, design notes

**When to read:** When adding/modifying characters, or understanding story structure

---

### `IMPLEMENTATION_GUIDE.md`
**Purpose:** Step-by-step guide for extending the game
**Read time:** 20 minutes (or reference specific tasks)
**Content:** Locked vs. extensible areas, 5 common tasks with code examples, code style, testing, pitfalls, checklist

**When to read:** Before making changes; reference specific tasks as needed

---

## ⚡ Ultra-Quick Lookup

**I want to...**

| Task | Go To | Time |
|------|-------|------|
| Get started | README.md | 5 min |
| Understand scope | GAME_DESIGN_DECISIONS.md | 20 min |
| Add support conversation | IMPLEMENTATION_GUIDE.md → Task 1 | 10 min |
| Adjust character stats | IMPLEMENTATION_GUIDE.md → Task 3 | 5 min |
| Add a new map | IMPLEMENTATION_GUIDE.md → Task 4 | 15 min |
| Find character role | CHARACTER_STORY_ROLES.md | 2 min |
| Understand what changed | PROGRESS_TRACKER.md | 10 min |
| Verify implementation | tests/run_tests.py | 1 min |
| Report a bug | IMPLEMENTATION_GUIDE.md → Part 8 | 5 min |
| Understand architecture | GAME_DESIGN_DECISIONS.md's "Module Architecture" section (original) | 30 min |

---

## 📖 Reading Paths

### Path 1: "I'm new, where do I start?"
1. `00_START_HERE.txt` (2 min)
2. `README.md` (5 min)
3. `GAME_DESIGN_DECISIONS.md` (20 min)
4. `IMPLEMENTATION_GUIDE.md` (20 min)

**Total:** ~45 minutes to be ready to code

### Path 2: "I want to make a quick change"
1. Find your task in `IMPLEMENTATION_GUIDE.md`
2. Follow the step-by-step instructions
3. Run `python3 tests/run_tests.py` to verify

**Total:** 10–30 minutes depending on task

### Path 3: "I want to understand the full scope"
1. `GAME_DESIGN_DECISIONS.md` (20 min)
2. `CHARACTER_STORY_ROLES.md` (10 min)
3. `IMPLEMENTATION_COMPLETE.md` (15 min)
4. `PROGRESS_TRACKER.md` (10 min)

**Total:** ~55 minutes for deep understanding

### Path 4: "I want to verify everything works"
1. `README.md` → Quick Start section
2. Run `python3 tests/run_tests.py`
3. Read `PROGRESS_TRACKER.md` for what was implemented
4. Review modified files: `save_state_updated.py`, `maps.py`

**Total:** ~10 minutes to verify

---

## 🚀 Getting Unstuck

**Problem:** "I don't know what's locked and what I can change"
→ Read: `GAME_DESIGN_DECISIONS.md` → "Locked vs. Extensible Decisions"

**Problem:** "I want to add a new character"
→ Read: `CHARACTER_STORY_ROLES.md` → "Design Decisions" (it's locked)
→ Alternative: `IMPLEMENTATION_GUIDE.md` → Part 2 (locked decisions)

**Problem:** "I don't understand how the test suite works"
→ Read: `IMPLEMENTATION_GUIDE.md` → "Part 4: Testing Your Changes"
→ Run: `python3 tests/run_tests.py`

**Problem:** "I broke the game. How do I fix it?"
→ Read: `IMPLEMENTATION_GUIDE.md` → "Part 6: Common Pitfalls"
→ Check: All 29 tests should pass after your fix

**Problem:** "I want to know what changed in Item #X"
→ Read: `PROGRESS_TRACKER.md` → Item #X section

**Problem:** "I need to understand the class tree"
→ Read: `GAME_DESIGN_DECISIONS.md` → "Promotion System"
→ Reference: `CHARACTER_STORY_ROLES.md` for character promotions

---

## 📋 File Checklist

Essential files to read in order:

- [ ] `00_START_HERE.txt`
- [ ] `README.md`
- [ ] `GAME_DESIGN_DECISIONS.md` (at least skim)
- [ ] `CHARACTER_STORY_ROLES.md`
- [ ] `IMPLEMENTATION_GUIDE.md` (reference as needed)

Optional but recommended:

- [ ] `IMPLEMENTATION_COMPLETE.md` (for full context)
- [ ] `PROGRESS_TRACKER.md` (for details on each item)

For reference only:

- [ ] Code files (`save_state_updated.py`, `maps.py`)
- [ ] Test files (only if debugging tests)

---

## 💡 Pro Tips

1. **Before making changes:** Always read the relevant section of `GAME_DESIGN_DECISIONS.md` to check if it's locked
2. **When stuck:** Search this document for your question using Ctrl+F
3. **For code examples:** Check `IMPLEMENTATION_GUIDE.md` for the exact pattern
4. **To verify changes:** Run `python3 tests/run_tests.py` — all 29 tests should pass
5. **For style questions:** See `IMPLEMENTATION_GUIDE.md` → "Part 5: Code Style Guidelines"

---

## 🎓 Learning Resources

**Want to understand:**

| Topic | Source |
|-------|--------|
| Game scope & campaigns | GAME_DESIGN_DECISIONS.md |
| Character arcs & story roles | CHARACTER_STORY_ROLES.md |
| System architecture | GAME_DESIGN_DECISIONS.md's "Module Architecture" section (original docs) |
| How to extend without breaking | IMPLEMENTATION_GUIDE.md |
| Test structure | tests/run_tests.py |
| Combat system | combat_updated.py (in python code) |
| Class promotions | class_tree.py (in python code) |
| Save/load mechanics | save_state_updated.py (modified file) |

---

This quick reference covers ~95% of questions contributors will ask. For anything not listed, check the original architecture documentation or ask in the codebase.

Last updated: July 17, 2026
