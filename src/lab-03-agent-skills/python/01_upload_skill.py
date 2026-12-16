"""Step 1: upload the skill to your workspace with the Skills API.

Run:  uv run 01_upload_skill.py

What to notice:
- A skill is just a folder with a SKILL.md at its root, plus any other files it needs: here a
  policy, a report template and a Python script (see ../skills/weekly-ticket-report/).
- SKILL.md starts with frontmatter. Its `name` and `description` are what Claude sees up front;
  everything else is read only when Claude decides the skill is relevant.
- The first upload creates the skill. Running this again uploads a new *version* of the same
  skill, so edit the skill's files and re-run to update it.
- Uploaded skills are private to your workspace. Step 4 deletes it again.
"""

import anthropic
from dotenv import load_dotenv
from skill_helpers import find_skill, skill_files, skill_name

load_dotenv()  # loads the repo-root .env if present (optional)


def main() -> None:
    client = anthropic.Anthropic()
    name = skill_name()
    files = skill_files()
    print(f"Skill: {name}")
    for path, content in files:
        print(f"  {path}  ({len(content)} bytes)")

    existing = find_skill(client)
    if existing is None:
        skill = client.skills.create(files=files, display_name=name)
        print(f"\nCreated skill {skill.id} (version {skill.latest_version_id}).")
    else:
        version = client.skills.versions.create(existing.id, files=files)
        print(f"\nThe skill already existed ({existing.id}). Uploaded a new version: {version.id}.")
    print("Next: run step 2 (no skill), then step 3 (with the skill), and compare the reports.")


if __name__ == "__main__":
    main()
