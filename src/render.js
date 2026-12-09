import source from "../index.omd?raw";
import { headingAttributes, uniqueHeadingIds } from "../vendor/markdown-engine/markdown/headings.ts";
import { parse } from "../vendor/markdown-engine/markdown/parser.ts";
import { renderHtml } from "../vendor/markdown-engine/markdown/renderers/html.ts";
import { tableOfContents } from "../vendor/markdown-engine/markdown/tableOfContents.ts";

export function renderArticle() {
  return renderHtml(parse(source), {
    wrapperClass: "markdown-body md-numbered",
    blockState: false,
    externalLinks: true,
    headingAnchors: true,
    footnotes: "section",
    codeFrames: true,
    tabs: true,
    blockAttributes: true,
    styleBlocks: true,
    transform: [headingAttributes(), uniqueHeadingIds(), tableOfContents()],
  });
}
