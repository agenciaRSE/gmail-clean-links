---
name: gmail-clean-links
description: Stops the Gmail connector from turning the URLs and domains of an email into Google redirect links (https://www.google.com/url?q=...&source=gmail&ust=...&sa=E). Use it ALWAYS before creating or updating a draft, replying or sending with the Gmail connector (create_draft, update_draft, reply, send_message) when the text contains a URL, a domain (example.com) or www. Also when the user says the links of a draft "come out with google.com/url", "with the Google redirect" or "salen con el coso de Google".
---

# Clean links in Gmail emails

## The problem

The Gmail connector turns every URL or domain it recognises into a link and stores it in the draft as a Google redirect: `https://www.google.com/url?q=<url>&source=gmail&ust=…&sa=E`.

- With `body` (plain text), the redirect is **written into the text**: the recipient sees `google.com/url?q=…`.
- With `htmlBody`, it also rewrites the `href` of your own `<a href>` and the URLs inside a `<span>`.
- It is stored like that in the draft, not only when read back through the API.
- The `ust` parameter expires, and then Google shows a "Redirect notice" page.

The only thing that works: **split the URL with `<span>`** at `://` and at every dot of the host. Gmail no longer recognises it and the text looks exactly the same (`https://app.example.com/login`). An invisible character (word joiner, U+2060) does not work: Gmail strips it.

## How to use it

1. Write the email as plain text, as usual, in a UTF-8 file in a temporary folder.
2. Turn it into HTML:

   ```bash
   python "<this skill's directory>/scripts/clean_links.py" body.txt > body.html
   ```

   Use `python3` or `py` when `python` is not found. It splits URLs (`https://…`, `www.…`) and bare domains (`example.com`), escapes `&`, `<` and `>`, and turns line breaks into `<br>`. Email addresses (`name@example.com`) stay as they are: Gmail makes them `mailto:` links, without a redirect. Closing punctuation (`. , ; : ! ? ) ]`) stays outside the URL, unless a bracket is balanced inside it.
3. Pass the content of `body.html` as **`htmlBody`**, without `body`. If you pass `body` too, its plain text comes back with the redirects.
4. Check the draft: `get_draft` with `messageFormat: FULL_CONTENT`, save what it returns to a file and run

   ```bash
   python "<this skill's directory>/scripts/clean_links.py" --check draft.txt
   ```

   It must print `OK: no google.com/url links` (exit code 0). Otherwise it lists the redirects left (exit code 1): fix them and update the draft.

To fix a draft that already exists, call `update_draft` with the new `htmlBody`: it replaces the whole body.

## Limits

- There is no way to link text (`<a href>` "Dashboard"): the `href` always gets the redirect. Put the full URL on its own line.
- A split URL is not clickable in the draft, but it is once received: in Gmail the recipient sees a normal, clickable link to the real URL (checked on 2026-12-09).
- Keep the formatting simple: the script only adds `<div>`, `<br>` and `<span>`. Do not add your own `<a href>`.
