import { readFile, writeFile } from "node:fs/promises";

const username = process.env.GITHUB_USERNAME;
if (!username) {
  throw new Error("GITHUB_USERNAME is required.");
}

// Always show the most recently completed calendar year.
const year = new Date().getUTCFullYear() - 1;
const from = `${year}-01-01`;
const to = `${year}-12-31`;
const url = new URL(`https://github.com/users/${encodeURIComponent(username)}/contributions`);
url.searchParams.set("from", from);
url.searchParams.set("to", to);

const response = await fetch(url, {
  headers: {
    "User-Agent": "gokul1599-profile-contribution-stats/1.0",
    Accept: "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
    Referer: `https://github.com/${username}`,
  },
});

if (!response.ok) {
  throw new Error(`GitHub contribution calendar returned HTTP ${response.status}.`);
}

const html = await response.text();
const decodeText = (value) =>
  value
    .replace(/<[^>]*>/g, " ")
    .replace(/&nbsp;/g, " ")
    .replace(/&#39;|&apos;/g, "'")
    .replace(/&amp;/g, "&")
    .replace(/&comma;/g, ",")
    .replace(/\s+/g, " ")
    .trim();

// Prefer GitHub's own year heading when present. Otherwise sum the daily
// data-count values from the exact calendar year and verify every day exists.
const headings = [...html.matchAll(/<h2\b[^>]*>([\s\S]*?)<\/h2>/gi)]
  .map((match) => decodeText(match[1]));
const heading = headings.find((text) => new RegExp(`\\b\\d[\\d,]*\\s+contributions?\\s+in\\s+${year}\\b`, "i").test(text));
const headingCount = heading?.match(/([\d,]+)\s+contributions?\s+in\s+\d{4}/i)?.[1];

let total;
if (headingCount) {
  total = Number(headingCount.replace(/,/g, ""));
} else {
  const dayCounts = new Map();
  const tags = html.match(/<[^>]*\bdata-date=(?:"[^"]+"|'[^']+')[^>]*>/g) ?? [];

  for (const tag of tags) {
    const date = tag.match(/\bdata-date=(?:"([^"]+)"|'([^']+)')/);
    const count = tag.match(/\bdata-count=(?:"(\d+)"|'(\d+)')/);
    const day = date?.[1] ?? date?.[2];
    const value = count?.[1] ?? count?.[2];

    if (day?.startsWith(`${year}-`) && value !== undefined) {
      dayCounts.set(day, Number(value));
    }
  }

  const expectedDays = (Date.UTC(year + 1, 0, 1) - Date.UTC(year, 0, 1)) / 86_400_000;
  if (dayCounts.size !== expectedDays) {
    throw new Error(
      `Could not verify the full ${year} calendar: found ${dayCounts.size} of ${expectedDays} days and no matching year total.`,
    );
  }
  total = [...dayCounts.values()].reduce((sum, value) => sum + value, 0);
}

if (!Number.isSafeInteger(total) || total < 0) {
  throw new Error(`GitHub returned an invalid ${year} contribution total.`);
}

const svgPath = "assets/github-stats.svg";
let svg = await readFile(svgPath, "utf8");

const labelPattern = />Contributed to \(last year\):<\/text>/;
if (!labelPattern.test(svg)) {
  throw new Error("Expected contribution row label was not found in the stats SVG.");
}
svg = svg.replace(labelPattern, `>${year} Contributions:</text>`);

const valuePattern = /(<text\b[^>]*\bdata-testid="contribs"[^>]*>)[\s\S]*?(<\/text>)/;
if (!valuePattern.test(svg)) {
  throw new Error("Expected contribution value was not found in the stats SVG.");
}
svg = svg.replace(valuePattern, (_match, opening, closing) => `${opening}${total}${closing}`);

const descriptionPattern = /Contributed to \(last year\):\s*[\d,]+/;
if (descriptionPattern.test(svg)) {
  svg = svg.replace(descriptionPattern, `${year} Contributions: ${total.toLocaleString("en-US")}`);
} else {
  throw new Error("Expected contribution description was not found in the stats SVG.");
}

await writeFile(svgPath, svg, "utf8");
console.log(`Updated ${svgPath}: ${total.toLocaleString("en-US")} GitHub contributions in ${year}.`);
