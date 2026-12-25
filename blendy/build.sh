#!/bin/sh
# src/ -> index.html (tek dosya, çevrimdışı çalışır)
cd "$(dirname "$0")" && npm install --silent && npx esbuild src/main.js --bundle --minify --format=esm --outfile=/tmp/blendy.js --log-level=warning &&
node -e 'const f=require("fs");f.writeFileSync("index.html",f.readFileSync("src/template.html","utf8").replace("/*BUNDLE*/",()=>f.readFileSync("/tmp/blendy.js","utf8").replace(/<\/script/g,"<\\/script")))'
