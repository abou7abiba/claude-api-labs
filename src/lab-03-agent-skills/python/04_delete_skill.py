"""Step 4: clean up. Delete the skill and all its versions from your workspace.

Run:  uv run 04_delete_skill.py

What to notice:
- Versions and the skill are deleted separately. The API won't delete a skill's only remaining
  version on its own (400 "cannot delete a Skill's only version"), so this deletes every older
  version, then the skill, which removes its last version with it.
- Run step 1 again any time to upload it fresh.
"""

import anthropic
from dotenv import load_dotenv
from skill_helpers import find_skill, skill_name

load_dotenv()  # loads the repo-root .env if present (optional)


def main() -> None:
    client = anthropic.Anthropic()
    skill = find_skill(client)
    if skill is None:
        print(f'Skill "{skill_name()}" not found in your workspace. Nothing to delete.')
        return

    versions = list(client.skills.versions.list(skill.id))
    for version in versions[1:]:  # keep one: the API refuses to delete a skill's last version
        client.skills.versions.delete(version.id, skill_id=skill.id)
        print(f"Deleted version {version.id}")
    client.skills.delete(skill.id)  # also removes the version that is left
    print(f"Deleted skill {skill.display_name} ({skill.id}) and its last version")


if __name__ == "__main__":
    main()
