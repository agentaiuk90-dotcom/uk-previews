# ENTIU GLOBAL 4.0 — ROLLBACK & SAFETY GUIDE

## 1. Pre-4.0 Safety Snapshot
- **Production branch (`main`):** Untouched during `entiu-global-4.0` development.
- **Immutable Git Tag:** `backup-pre-v4-main` points to the exact production commit (`9b5d938`) before any 4.0 changes.
- **Legacy 11,520 Engine (`js/engine.js`):** Preserved intact; never deleted until replacement multipage templates are approved by the owner.
- **Existing 111 Client Preview Directories:** Untouched.

## 2. Instant Rollback Procedure
If any future merge to `main` ever causes a regression:
```powershell
cd C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews
git checkout main
git reset --hard backup-pre-v4-main
git push --force-with-lease origin main
```
GitHub Pages restores the previous production state within 60 seconds.
