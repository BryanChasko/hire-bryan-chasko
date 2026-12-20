# resume spins

![resume spins header illustration](../art/sections/resume-spins-readme.webp)

a spin is one tailored resume source for one role family. the method stays
simple: start from the evidence pages, keep only claims with ledger rows, order
the strongest proof for that family first, and give the spin rationale its own
note beside the resume. contact detail stays out of this public surface; the
profile addresses are the contact path.

the hirefactory package prints any spin on request and runs the same tone and
ledger checks on spins as on every other public page. when a source row changes,
the spin changes in the same commit, so the two never drift.

## one-page factory

each folder also carries a one-page pdf rendered from
[one-page.json](one-page.json) by the package. typography leads the pdf: a
serif name, sans body, dates right-aligned, no scenery on a resume. wrapping
rebalances so no block ends on a two-word line. negotiation-stage detail such
as travel, relocation, or work terms never prints on a resume; it belongs in
conversation. the renderer refuses content that spills past one page, so a
spin stays one page by construction. rebuild every one-pager with
`hirefactory one-pages`, or one at a time with
`hirefactory one-page <role> -o <file>`. the pdf extra carries the drawing
tools: `pip install "hire-bryan-chasko-factory[pdf]"` from a checkout.

spin folders, each with resume, rationale, and one-page pdf:

- channel partnerships: [channel-partnerships](channel-partnerships)
- technical sales: [technical-sales](technical-sales)
- sales engineering: [sales-engineering](sales-engineering)
- partner programs: [partner-programs](partner-programs)
- community leadership: [community-leadership](community-leadership)

no spin names a specific employer. a named-employer version waits for bryan to
approve publishing it in conversation.
