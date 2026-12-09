import source from "../index.omd?raw";
import { uniqueHeadingIds } from "../vendor/markdown-engine/markdown/headings.ts";
import { parse } from "../vendor/markdown-engine/markdown/parser.ts";
import { renderHtml } from "../vendor/markdown-engine/markdown/renderers/html.ts";
import { tableOfContents } from "../vendor/markdown-engine/markdown/tableOfContents.ts";

export function renderArticle() {
  return renderHtml(parse(source), {
    wrapperClass: "markdown-body",
    blockState: false,
    externalLinks: true,
    headingAnchors: true,
    footnotes: "section",
    codeFrames: true,
    transform: [uniqueHeadingIds(), tableOfContents()],
  });
}
