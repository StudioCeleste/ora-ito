const fs = require("fs");
const path = require("path");

const MONTHS = {
  janvier: 1, "février": 2, mars: 3, avril: 4, mai: 5, juin: 6, juillet: 7, "août": 8,
  septembre: 9, octobre: 10, novembre: 11, "décembre": 12,
  january: 1, february: 2, march: 3, april: 4, may: 5, june: 6, july: 7, august: 8,
  september: 9, october: 10, november: 11, december: 12,
};

// "13 octobre 2010" or "October 13, 2010" -> "2010-10-13"
function isoDate(str) {
  if (!str) return "";
  const s = String(str).toLowerCase().replace(",", " ");
  const parts = s.split(/\s+/).filter(Boolean);
  let d, m, y;
  for (const p of parts) {
    if (MONTHS[p]) m = MONTHS[p];
    else if (/^\d{4}$/.test(p)) y = p;
    else if (/^\d{1,2}(er)?$/.test(p)) d = parseInt(p, 10);
  }
  if (!y || !m) return "";
  const pad = (n) => String(n).padStart(2, "0");
  return `${y}-${pad(m)}-${pad(d || 1)}`;
}

const SRC = "src";

// URL a source file gets with the permalink rule below.
function urlFor(rel) {
  const stem = rel.replace(/\.(md|html|njk|liquid)$/, "");
  return "/" + stem + ".html";
}

// Every page URL that exists, so hreflang only points at real pages.
const IGNORED = new Set(
  fs.readFileSync(".eleventyignore", "utf8").split("\n").map((l) => l.trim()).filter(Boolean)
);

function listPages(dir = SRC, acc = new Set()) {
  for (const name of fs.readdirSync(dir)) {
    if (name.startsWith("_") || name === "assets" || name === "admin") continue;
    const full = path.join(dir, name);
    if (IGNORED.has(full)) continue;
    if (fs.statSync(full).isDirectory()) listPages(full, acc);
    else if (/\.(md|html|njk)$/.test(name)) acc.add(urlFor(path.relative(SRC, full)));
  }
  return acc;
}

module.exports = function (eleventyConfig) {
  eleventyConfig.addPassthroughCopy("src/assets");
  eleventyConfig.addPassthroughCopy("src/admin");

  // /studio/item.html plutôt que /studio/item/index.html, comme les liens des grilles.
  eleventyConfig.addGlobalData("permalink", "{{ page.filePathStem }}.html");

  const pages = listPages();
  eleventyConfig.addGlobalData("pageUrls", () => Array.from(pages));

  // "/profil/index.html" -> "/profil/"
  eleventyConfig.addFilter("cleanUrl", (url) => (url || "/").replace(/index\.html$/, ""));

  // The same page in the other language, or "" if it does not exist.
  eleventyConfig.addFilter("altUrl", (url, locale) => {
    if (!url) return "";
    if (url.endsWith("/")) url += "index.html";
    const other = locale === "en" ? url.replace(/^\/en\//, "/") : "/en" + url;
    return pages.has(other) ? other : "";
  });

  eleventyConfig.addFilter("isoDate", isoDate);
  eleventyConfig.addFilter("json", (v) => JSON.stringify(v));

  // <title> : keeps it short, adds the brand only once.
  eleventyConfig.addFilter("seoTitle", (data) => {
    if (data.seo_title) return data.seo_title;
    const t = String(data.title || "").trim();
    const brand = String(data.brand || "").trim();
    const isProject = data.layout === "project.njk";
    if (isProject && brand && !/ora[\s-]*[iï]to/i.test(brand) && !t.toLowerCase().includes(brand.toLowerCase())) {
      return `${t} — ${brand} × Ora-ïto`;
    }
    if (/or[aà][\s-]*[iï]to/i.test(t)) return t;
    return isProject ? `${t} — design Ora-ïto` : `${t} — Ora-ïto`;
  });

  return {
    dir: { input: SRC, output: "_site", includes: "_includes", data: "_data" },
    templateFormats: ["html", "njk", "md", "liquid"],
    htmlTemplateEngine: "njk",
    markdownTemplateEngine: "njk",
  };
};
