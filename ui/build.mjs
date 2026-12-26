import { build } from "esbuild";
import { copyFile, writeFile } from "node:fs/promises";
const result = await build({
  entryPoints: ["src/main.jsx"],
  outfile: "dist/laneway.js",
  metafile: true,
  minify: true,
  bundle: true,
  target: "es2020",
  treeShaking: true,
  legalComments: "eof",
  define: { "process.env.NODE_ENV": '"production"' },
});
await copyFile("src/index.html", "dist/index.html");
await copyFile("src/mark.svg", "dist/mark.svg");
if (process.env.LANE_BUILD_META)
  await writeFile(process.env.LANE_BUILD_META, JSON.stringify(result.metafile));
console.log("Built", Object.keys(result.metafile.outputs).join(", "));
