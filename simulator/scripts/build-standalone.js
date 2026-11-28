// Builds dist/bucknell-simulator.html: one self-contained file (CSS and JS inlined) to email, put on a USB stick or open offline.
// Run: node scripts/build-standalone.js
const fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..");
let html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const read = (f) => fs.readFileSync(path.join(root, f), "utf8");
html = html.replace('<link rel="stylesheet" href="assets/styles.css">', "<style>\n" + read("assets/styles.css") + "</style>");
html = html.replace('<script src="assets/model.js"></script>', "<script>\n" + read("assets/model.js") + "</script>");
html = html.replace('<script src="assets/app.js"></script>', "<script>\n" + read("assets/app.js") + "</script>");
fs.mkdirSync(path.join(root, "dist"), { recursive: true });
fs.writeFileSync(path.join(root, "dist", "bucknell-simulator.html"), html);
console.log("Wrote dist/bucknell-simulator.html (" + Math.round(html.length / 1024) + " KB)");
