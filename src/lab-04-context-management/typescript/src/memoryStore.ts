/**
 * A client-side storage backend for the memory tool: plain files on your disk.
 *
 * Claude sends commands (view, create, str_replace, insert, delete, rename) on paths under
 * /memories. You decide where they really go. Here: ../memory/memories/, the same folder the
 * Python version uses. Swap this file for a database or an encrypted store without changing
 * anything else. Result strings follow the memory tool documentation.
 */
import type { MemoryToolHandlers } from "@anthropic-ai/sdk/helpers/beta/memory";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";

export function localMemoryStore(baseDir: string): MemoryToolHandlers {
  const root = resolve(baseDir, "memories");
  mkdirSync(root, { recursive: true });

  /** Map a /memories/... path to a real path, refusing anything outside the root. */
  const real = (path: string): string => {
    if (!path.startsWith("/memories")) throw new Error(`Path must start with /memories, got: ${path}`);
    const full = resolve(root, path.slice("/memories".length).replace(/^\/+/, ""));
    if (full !== root && !full.startsWith(root + sep)) throw new Error(`Path ${path} would escape /memories directory`);
    return full;
  };
  const isRoot = (path: string): boolean => real(path) === root;
  const size = (bytes: number): string => (bytes < 1024 ? `${bytes}B` : `${(bytes / 1024).toFixed(1)}K`);
  const lines = (full: string): string[] => readFileSync(full, "utf8").split("\n");

  return {
    view({ path, view_range }) {
      const full = real(path);
      if (!existsSync(full)) return `The path ${path} does not exist. Please provide a valid path.`;
      if (statSync(full).isDirectory()) {
        const items: string[] = [];
        const walk = (dir: string, depth: number) => {
          for (const name of readdirSync(dir).sort()) {
            if (name.startsWith(".") || name === "node_modules") continue;
            const child = join(dir, name);
            const shown = `/memories/${relative(root, child).split(sep).join("/")}`;
            const stat = statSync(child);
            items.push(`${size(stat.size)}\t${shown}${stat.isDirectory() ? "/" : ""}`);
            if (stat.isDirectory() && depth < 2) walk(child, depth + 1);
          }
        };
        walk(full, 1);
        return `Here're the files and directories up to 2 levels deep in ${path}, excluding hidden items and node_modules:\n${items.join("\n")}`;
      }
      const all = lines(full);
      const [start, end] = view_range ?? [1, all.length];
      const shown = all.slice(start - 1, end === -1 ? all.length : end);
      return `Here's the content of ${path} with line numbers:\n` + shown.map((l, i) => `${String(start + i).padStart(6)}\t${l}`).join("\n");
    },
    create({ path, file_text }) {
      const full = real(path);
      mkdirSync(dirname(full), { recursive: true });
      writeFileSync(full, file_text, "utf8"); // "creates or overwrites"
      return `File created successfully at: ${path}`;
    },
    str_replace({ path, old_str, new_str }) {
      const full = real(path);
      if (!existsSync(full)) return `Error: The path ${path} does not exist`;
      const text = readFileSync(full, "utf8");
      const count = text.split(old_str).length - 1;
      if (count === 0) return `No replacement was performed, old_str \`${old_str}\` did not appear verbatim in ${path}.`;
      if (count > 1) return `No replacement was performed. Multiple occurrences of old_str \`${old_str}\` in ${path}.`;
      writeFileSync(full, text.replace(old_str, new_str ?? ""), "utf8");
      return "The memory file has been edited.";
    },
    insert({ path, insert_line, insert_text }) {
      const full = real(path);
      if (!existsSync(full)) return `Error: The path ${path} does not exist`;
      const all = lines(full);
      if (insert_line < 0 || insert_line > all.length) {
        return `Error: Invalid \`insert_line\` parameter: ${insert_line}. It should be within the range of lines of the file: [0, ${all.length}]`;
      }
      all.splice(insert_line, 0, ...insert_text.split("\n"));
      writeFileSync(full, all.join("\n"), "utf8");
      return `The file ${path} has been edited.`;
    },
    delete({ path }) {
      if (isRoot(path)) return "Error: Cannot delete the /memories directory itself";
      const full = real(path);
      if (!existsSync(full)) return `Error: The path ${path} does not exist`;
      rmSync(full, { recursive: true });
      return `Successfully deleted ${path}`;
    },
    rename({ old_path, new_path }) {
      if (isRoot(old_path)) return "Error: Cannot rename the /memories directory itself";
      const [from, to] = [real(old_path), real(new_path)];
      if (!existsSync(from)) return `Error: The path ${old_path} does not exist`;
      if (existsSync(to)) return `Error: The destination ${new_path} already exists`;
      mkdirSync(dirname(to), { recursive: true });
      renameSync(from, to);
      return `Successfully renamed ${old_path} to ${new_path}`;
    },
  };
}
