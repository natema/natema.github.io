# Working on this website

Personal academic website built with [Franklin.jl](https://franklinjl.org/).
Pages are the Markdown files in the repository root (`index.md`, `cv.md`,
`research.md`, `publications.md`, ...). Pushing to `main` triggers the GitHub
Actions workflow in `.github/workflows/Deploy.yml`, which builds the site and
publishes it to the `gh-pages` branch.

## Before committing a change to the site

1. **Check the publication list against HAL.** `publications.md` is a static,
   hand-curated list. Run

   ```sh
   python3 scripts/hal_publications.py check
   ```

   It lists HAL records that are not on the page yet, each as a ready-to-paste
   Markdown entry. Add each one to the right section of `publications.md`, or,
   if it should not be listed (a poster, a superseded preprint, supplementary
   material), add its id with a short reason to `scripts/hal_excluded.txt`.
   Tell the user what the check found.

   Conventions of `publications.md` (the script prints HAL's raw metadata,
   so adapt each new entry to them):
   - The page is organized by year (`## 2026`, newest first, with the year
     index line at the top listing every year), and within each year by type
     (`###` subsections, in this order, only those that have entries):
     Conference papers, Journal articles, Preprints, Edited proceedings,
     Theses, Reports, data and other. The year of a conference paper is the
     venue's year; otherwise the publication year.
   - When a preprint is accepted, move its entry to the venue's year and type
     (the check script does not notice type changes on HAL).
   - Conference venues are written `*ACRONYM YEAR (Full name)*`, e.g.
     `*PODC 2026 (ACM Symposium on Principles of Distributed Computing)*`,
     with no separate trailing year.
   - Check that DOI links resolve (HAL sometimes has wrong or unregistered
     DOIs), label arXiv DOIs as arXiv links, and fix author-name typos
     inherited from HAL.
2. **Keep pages consistent.** Some facts appear on several pages (for example
   the group members in both `research.md` and `cv.md`): update all of them.
3. **Preview locally** when a change affects layout or Markdown structure
   (see below).

## Local preview

```sh
julia --project=. -e 'using Pkg; Pkg.instantiate(); using Franklin; serve(port=8000, launch=false)'
```

The site is then served at http://localhost:8000/ and rebuilt on every save.
Stop the server when done.

## Markdown pitfalls in Franklin

- Keep a link's text `[...]` on a single line, especially inside list items:
  a link label split across lines is not parsed and is shown as raw text.
- `$` starts LaTeX math, and `{{ ... }}` is Franklin template syntax: escape
  them (`\$`) when they are meant literally.
- Files that must not become pages or be copied to the site (such as this one)
  belong in the `ignore` list of `config.md`.
