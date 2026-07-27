# Security policy

## Reporting a vulnerability

Do not open a public issue for a vulnerability or exposed credential.

Use GitHub's private vulnerability reporting for this repository:

https://github.com/shelfaivision/shelf-ai-vision-examples/security/advisories/new

Include the affected file or behavior, reproduction steps, expected impact,
and any suggested mitigation. Do not include live API keys or customer shelf
images in the report.

## API keys

This repository never needs a Shelf AI Vision origin secret or an internal
service token. Users provide their own RapidAPI application key through an
environment variable or the Streamlit password field.

If a key is accidentally committed, revoke it in RapidAPI immediately and
remove it from Git history before publishing the branch.
