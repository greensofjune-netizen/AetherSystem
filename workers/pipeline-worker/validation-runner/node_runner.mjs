import { readFileSync, readdirSync } from "node:fs";
import { extname, join, relative } from "node:path";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const require = createRequire("/usr/local/lib/node_modules/typescript/package.json");
const typescript = require("typescript");
const root = process.argv[3] || "/workspace";
const action = process.argv[2];
const sourceExtensions = new Set([".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"]);
const testPattern = /(?:^|\/)(?:test[^/]*|tests)(?:\/|$)|\.(?:test|spec)\.(?:[cm]?js|tsx?|mts|cts)$/;

function walk(directory) {
  const files = [];
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    if (entry.name === "node_modules" || entry.name === ".git") continue;
    const path = join(directory, entry.name);
    if (entry.isDirectory()) files.push(...walk(path));
    else if (entry.isFile()) files.push(path);
  }
  return files;
}

const allFiles = walk(root);
if (action === "lint") {
  const sources = allFiles.filter((file) => sourceExtensions.has(extname(file)));
  if (!sources.length) {
    console.error("No JavaScript or TypeScript source files were found.");
    process.exit(2);
  }

  const failures = [];
  for (const file of sources) {
    if ([".ts", ".tsx", ".mts", ".cts", ".jsx"].includes(extname(file))) {
      const source = readFileSync(file, "utf8");
      const result = typescript.transpileModule(source, {
        fileName: file,
        reportDiagnostics: true,
        compilerOptions: {
          jsx: typescript.JsxEmit.ReactJSX,
          module: typescript.ModuleKind.NodeNext,
          target: typescript.ScriptTarget.ES2022,
        },
      });
      if (result.diagnostics?.length) {
        failures.push(...result.diagnostics.map((diagnostic) =>
          `${relative(root, file)}: ${typescript.flattenDiagnosticMessageText(diagnostic.messageText, " ")}`
        ));
      }
    } else {
      const result = spawnSync(process.execPath, ["--check", file], { encoding: "utf8", timeout: 15000 });
      if (result.status !== 0) failures.push(`${relative(root, file)}: ${(result.stderr || "syntax check failed").trim()}`);
    }
  }

  if (failures.length) {
    console.error(failures.slice(0, 20).join("\n"));
    process.exit(1);
  }
  console.log(`Syntax checks passed for ${sources.length} JavaScript/TypeScript files.`);
} else if (action === "test") {
  const tests = allFiles.filter((file) => testPattern.test(relative(root, file)) && sourceExtensions.has(extname(file)));
  if (!tests.length) {
    console.error("No JavaScript or TypeScript test files were found.");
    process.exit(2);
  }
  const result = spawnSync(process.execPath, ["--experimental-strip-types", "--test", ...tests], {
    cwd: root,
    encoding: "utf8",
    timeout: 60000,
  });
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  process.exit(result.status ?? 1);
} else if (action === "build") {
  const packagePath = join(root, "package.json");
  let packageData;
  try {
    packageData = JSON.parse(readFileSync(packagePath, "utf8"));
  } catch {
    console.error("A valid package.json is required for a build check.");
    process.exit(2);
  }
  if (typeof packageData.scripts?.build !== "string") {
    console.error("No build script is declared in package.json.");
    process.exit(2);
  }
  const result = spawnSync("npm", ["run", "build"], {
    cwd: root,
    encoding: "utf8",
    timeout: 60000,
  });
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  process.exit(result.status ?? 1);
} else {
  console.error("Unsupported validation action.");
  process.exit(2);
}