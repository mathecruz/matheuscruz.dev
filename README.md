# matheuscruz.dev

Portfolio and resume of Matheus Cruz, in English and Portuguese.

Plain HTML, CSS, and JavaScript in `public/`, no build step. Pushing to `main` syncs `public/` to the S3 bucket behind CloudFront, deleting files that are no longer in `public/`. The site is served only at matheuscruz.dev.

## Run locally

```bash
python3 -m http.server 7777 -d public
```

## Resume PDFs

The resume text lives in `cv/resume-en.md` and `cv/resume-pt.md`. After editing them, rebuild the PDFs in `public/assets/` with Google Chrome installed:

```bash
python3 cv/build.py
```
