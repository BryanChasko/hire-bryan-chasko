# art lane

art here follows the house workflow rules: the workflow lives in this
repository as json, the seed or prompt sits beside the output, and the export
strips metadata at a fixed quality so bytes repeat for the same inputs.

two lanes feed this folder. repeatable art runs from fixed-seed workflow json
files in the workflows folder; edit the file, never a live graph. gentle
supporting art may come from the image service with its prompt archived beside
the output, used sparingly where a workflow or a photo would be heavier than
the job needs. gentle pieces never carry lettering, prices, or claims.

## outputs

- banner: [output/workshop-banner.webp](output/workshop-banner.webp), from
  [workflows/workshop-banner.json](workflows/workshop-banner.json)

## log

workflow,seed,output,sha256,source_sha256,date is the shape of
[output-log.csv](output-log.csv). each row names the workflow file, the seed
value from that file, the output path, and the sha256 of the output bytes. a
reader rebuilds an image by running the workflow, then the export script:

`python3 scripts/export_webp.py <source> art/output/<name>.webp`
