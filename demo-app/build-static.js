/**
 * Static build script for demo-app
 * Copies assets to dist/ folder
 */
const fs   = require('fs');
const path = require('path');

const src  = __dirname;
const dist = path.join(__dirname, 'dist');

fs.mkdirSync(dist, { recursive: true });

// Copy index.html and assets
['index.html'].forEach(file => {
  const srcPath  = path.join(src, file);
  const destPath = path.join(dist, file);
  if (fs.existsSync(srcPath)) {
    fs.copyFileSync(srcPath, destPath);
    console.log(`✓ Copied ${file}`);
  }
});

// Copy assets folder if exists
const assetsDir = path.join(src, 'assets');
if (fs.existsSync(assetsDir)) {
  copyDir(assetsDir, path.join(dist, 'assets'));
  console.log('✓ Copied assets/');
}

function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath  = path.join(src,  entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) copyDir(srcPath, destPath);
    else fs.copyFileSync(srcPath, destPath);
  }
}

console.log('✓ Build complete → dist/');
