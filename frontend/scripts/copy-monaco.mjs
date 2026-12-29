// Chép bộ Monaco Editor từ node_modules sang public/monaco để trình soạn thảo chạy được khi không có mạng.
// Tự chạy sau `npm install` (postinstall). Thư mục public/monaco không đưa lên Git.
import { cp, readFile, rm, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const source = path.join(root, "node_modules", "monaco-editor");
const target = path.join(root, "public", "monaco");
const stamp = path.join(target, "version.txt");

const { version } = JSON.parse(await readFile(path.join(source, "package.json"), "utf8"));
const current = existsSync(stamp) ? (await readFile(stamp, "utf8")).trim() : null;

if (current === version) {
  console.log(`Monaco Editor ${version} đã có sẵn trong public/monaco.`);
} else {
  await rm(target, { recursive: true, force: true });
  await cp(path.join(source, "min", "vs"), path.join(target, "vs"), { recursive: true });
  await writeFile(stamp, version);
  console.log(`Đã chép Monaco Editor ${version} vào public/monaco.`);
}
