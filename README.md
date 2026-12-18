# Quantum-Safe Login Checker

**Is your password quantum-safe the whole way?**

When you log in to a website, your password travels to the site's servers encrypted with HTTPS. Today's encryption could be broken by large quantum computers, which experts expect in the 2030s. Attackers can already **record encrypted traffic now and decrypt it later** ("harvest now, decrypt later").

Many websites have started using **post-quantum (PQ)** encryption on their homepage. But your password or card number often goes somewhere else: a separate login service, a payment processor, or third-party scripts. If any one of those connections isn't post-quantum, that is the **weakest link**.

This project measures that gap and helps people see it.

## What it includes

1. **The study:** a scanner that checks 10,000 popular homepages for context, and a crawler that checks the login pages of about 180 sites people trust with passwords (banks, health care, universities, government, shopping, email and more) to find which ones send your password over connections that aren't yet quantum-safe.
2. **The Firefox extension:** grades any page you visit from A to F based on the weakest link in where your password or payment data goes.

## Status

Work in progress. Started December 2026, launch target January 4, 2027.

- [x] Hand-test sites with OpenSSL
- [x] Python scanner: check whether a server supports PQ key exchange (X25519MLKEM768)
- [x] Homepage scan of the top 200 sites (81% post-quantum)
- [ ] Homepage scan of the top 10,000 sites
- [ ] Category scan of about 180 sites people log in to
- [ ] Login-page crawler and weakest-link analysis
- [ ] Full study with charts
- [ ] Firefox extension
- [ ] Published report

## How it works

- **Scanner (Python + OpenSSL 3.5):** connects to a server and offers only the hybrid post-quantum key exchange X25519MLKEM768, which combines today's X25519 with NIST's new ML-KEM standard. If the server accepts, the connection is post-quantum.
- **Crawler (Python + Playwright):** opens a site's login page in a headless browser and records where the password form sends data and every server the page talks to. It never types, logs in or submits anything.
- **Extension (JavaScript, Firefox):** uses Firefox's `webRequest.getSecurityInfo` to read each connection's key exchange, finds password and payment fields, and shows a grade. Everything stays on your computer.

## Key terms

- **PQC (post-quantum cryptography):** new encryption math that quantum computers can't break.
- **ML-KEM:** the post-quantum key exchange standard NIST published in 2024 (formerly Kyber).
- **Hybrid key exchange:** using the old and new methods together, so an attacker must break both.

## Ethics and limits

- Only public pages are loaded. Nothing is typed or submitted.
- Scans are slow and rate-limited, and the scanner identifies itself.
- "Not PQ" does not mean a site is hacked or insecure today. It means its traffic is not yet protected against future quantum decryption.
- The project checks key exchange only. Certificates and signatures are a separate, less urgent step in the PQ migration.

## Author

Sanjay Sudhakar, Computer Science, University of Colorado Boulder
