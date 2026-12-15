# Skill map

`SKILL.md` and the role-context files name skills by placeholder. Replace each with the mapped skill
name when you compose a dispatch or invoke the skill yourself. Workers must receive only literal
names.

| Role                   | Placeholder               | Skill                   |
| ---------------------- | ------------------------- | ----------------------- |
| Code review lens       | `{code-review-skill}`     | `code-review-local`     |
| Security review lens   | `{security-review-skill}` | `security-review-local` |
| Git commits            | `{commit-skill}`          | `git-commit`            |
| Simplify pass          | `{simplify-skill}`        | `simplify-code`         |
| Adversarial QA         | `{adversarial-qa-skill}`  | `adversarial-review`    |
| Browser verification   | `{browser-skill}`         | `orca-cli`              |
| Test design            | `{test-skill}`            | `writing-useful-tests`  |
| Comment quality        | `{comment-skill}`         | `writing-useful-comments` |
| Human review interface | `{human-review-skill}`    | `crit`                  |
| PR creation            | `{pr-skill}`              | `pr-create`             |
