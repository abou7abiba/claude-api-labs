import { existsSync } from "node:fs";
import path from "node:path";

/**
 * Loads the nearest .env file, walking up from the current directory (normally the
 * repo-root .env). This is optional: with `ant auth login` or an exported
 * ANTHROPIC_API_KEY, no .env file is needed.
 */
export function loadEnv(): void {
  let dir = process.cwd();
  while (true) {
    const candidate = path.join(dir, ".env");
    if (existsSync(candidate)) {
      process.loadEnvFile(candidate);
      return;
    }
    const parent = path.dirname(dir);
    if (parent === dir) return;
    dir = parent;
  }
}
