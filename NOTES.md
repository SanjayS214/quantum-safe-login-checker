# Notes

## Day 2 (Dec 17, 2026): first hand tests

**Setup:** Ubuntu 26.04 on WSL, OpenSSL 3.5.5.

**Test command** (offers ONLY the post-quantum hybrid X25519MLKEM768):

```
openssl s_client -connect SITE:443 -servername SITE -groups X25519MLKEM768 -brief </dev/null
```

### Results

| Site | Result | TLS version | What I saw |
| --- | --- | --- | --- |
| cloudflare.com | PQ | 1.3 | `Negotiated TLS1.3 group: X25519MLKEM768` |
| google.com | PQ | 1.3 | `Negotiated TLS1.3 group: X25519MLKEM768` |
| chase.com | PQ | 1.3 | `Negotiated TLS1.3 group: X25519MLKEM768` |
| amazon.com | Not PQ | none | `handshake failure`, `SSL alert number 40` |
| colorado.edu | Not PQ | 1.2 | Connected, but with TLS 1.2 and no group line |

### What I learned

- **3 of 5 sites accepted the post-quantum hybrid.** Big tech and a big bank are already PQ.
- **amazon.com refused.** When we offered only the PQ option, its server hung up (`handshake failure`). Its server doesn't support PQ key exchange yet. (I tested `amazon.com`, not `www.amazon.com`. They might be different servers.)
- **colorado.edu is the surprise.** The connection *succeeded*, but only by falling back to the older TLS 1.2, which can't do post-quantum at all. The cipher `AES128-GCM-SHA256` also means it used plain RSA key exchange, an older method that doesn't even have "forward secrecy" (if the server's key ever leaks, past recorded traffic can be decrypted, no quantum computer needed). *(My interpretation; to double-check with a normal handshake.)*
- **Lesson for the scanner:** "connection established" does NOT mean PQ. The scanner must look for the `Negotiated TLS1.3 group: X25519MLKEM768` line.
- **Signatures are still classical everywhere.** `Signature type` showed ECDSA or RSA on every site. That's expected: post-quantum certificates aren't deployed on the web yet, and my project focuses on key exchange, the urgent part.

### Scanner run (scan.py)

`python3 scan.py cloudflare.com google.com chase.com amazon.com www.amazon.com colorado.edu` matched every hand test.

**New finding:** `amazon.com` is not PQ, but `www.amazon.com` IS PQ. They are different servers: `amazon.com` only redirects you to `www.amazon.com`, which is where you actually shop and log in. **Lesson:** the study must scan the server people actually land on, not just the bare domain name.

### Questions to follow up

- Where does the CU Boulder login page (not the homepage) send passwords?
