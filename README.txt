ETUNES GITHUB PAGES VERSION

Files:
- index.html: form and page layout
- styles.css: responsive navy/white design
- app.js: browser-side appointment-letter PDF generation
- assets/etunes-logo.png: saved Etunes logo

IMPORTANT LIMITATIONS
- This is a static GitHub Pages site. It does not run Flask or Python.
- There is no shared HR database, employee submission dashboard, or secure HR login.
- Employee details are processed in the visitor's browser to create a PDF; they are not uploaded to a company server by this code.
- The original letterhead.pdf was not available, so the PDF uses a recreated navy-and-white header/footer, not the exact original letterhead.
- The current generator's terms have been carried over, including the proposed Rs. 300/month insurance deduction and notice wording that says the applicable notice period must be confirmed in writing. Review these terms before issuing any letter.

PUBLISHING
Upload the contents of this folder (not the folder itself) to the root of the GitHub repository, then enable GitHub Pages from Settings > Pages > Deploy from a branch > main > /(root).
