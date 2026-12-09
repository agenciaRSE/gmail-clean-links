#!/usr/bin/env python3
"""Turn the plain text of an email into the htmlBody for the Gmail connector,
so URLs and domains do not end up as google.com/url?q=... redirect links.

The Gmail connector (create_draft, update_draft, reply, send_message) turns
every URL or domain it recognises into a link and stores it as a Google
redirect (https://www.google.com/url?q=...&source=gmail&ust=...&sa=E), even
inside your own <a href> and inside <span>. What works: split the URL with
<span> at "://" and at every dot of the host. Gmail no longer recognises it
and the text looks exactly the same. An invisible character (word joiner,
U+2060) does not work: Gmail strips it.

Usage:
  python clean_links.py < body.txt           # plain text -> htmlBody
  python clean_links.py body.txt             # same, from a file
  python clean_links.py --check < draft.txt  # exit 1 if google.com/url is left

Input: the plain text of the email (normal line breaks), UTF-8.
Output: HTML ready for the htmlBody parameter (do not pass body as well).
"""
import html
import re
import sys

# URL with a scheme or www., up to whitespace, a quote or an angle bracket.
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
# Bare domain: dot-separated labels ending in a letters-only TLD (2-24).
DOMAIN_RE = re.compile(
    r"(?<![\w@./-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24})(?=[^\w-]|$)",
    re.IGNORECASE,
)
# Email addresses stay as they are (Gmail makes them mailto:, no redirect).
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Redirects left by Gmail, also when the draft is read back as JSON.
REDIRECT_RE = re.compile(r"https?://(?:www\.)?google\.[a-z.]+/url\?[^\s\"'<>\\]*", re.IGNORECASE)

TRAIL = ".,;:!?"
PAIRS = {")": "(", "]": "["}
DOT = "<span>.</span>"


def split_trailing(url: str) -> tuple[str, str]:
    """Move closing punctuation that belongs to the sentence out of the URL.

    "https://example.com/a)." -> ("https://example.com/a", ").") unless the
    bracket is balanced inside the URL, as in https://example.com/Foo_(bar).
    """
    tail = ""
    while url:
        last = url[-1]
        if last in TRAIL:
            pass
        elif last in PAIRS and url.count(last) > url.count(PAIRS[last]):
            pass
        else:
            break
        tail = last + tail
        url = url[:-1]
    return url, tail


def defuse_host(host: str) -> str:
    return DOT.join(html.escape(part, quote=False) for part in host.split("."))


def defuse_url(url: str) -> str:
    """https://a.b.c/x?y -> https<span>://</span>a<span>.</span>b<span>.</span>c/x?y"""
    url, tail = split_trailing(url)
    m = re.match(r"(?i)(https?)://([^/?#]*)(.*)", url, re.DOTALL)
    if m:
        scheme, host, rest = m.groups()
        out = f"{scheme}<span>://</span>{defuse_host(host)}"
    else:  # www.example.com/path
        idx = min((i for i in (url.find(c) for c in "/?#") if i >= 0), default=len(url))
        host, rest = url[:idx], url[idx:]
        out = defuse_host(host)
    return out + html.escape(rest, quote=False) + html.escape(tail, quote=False)


def convert_line(line: str) -> str:
    tokens = []

    def free(start: int) -> bool:
        return not any(s <= start < e for s, e, _ in tokens)

    for m in URL_RE.finditer(line):
        tokens.append((m.start(), m.end(), "url"))
    for m in EMAIL_RE.finditer(line):
        if free(m.start()):
            tokens.append((m.start(), m.end(), "email"))
    for m in DOMAIN_RE.finditer(line):
        if free(m.start(1)):
            tokens.append((m.start(1), m.end(1), "domain"))
    tokens.sort()

    out, pos = [], 0
    for s, e, kind in tokens:
        if s < pos:
            continue
        out.append(html.escape(line[pos:s], quote=False))
        frag = line[s:e]
        if kind == "url":
            out.append(defuse_url(frag))
        elif kind == "domain":
            out.append(defuse_host(frag))
        else:
            out.append(html.escape(frag, quote=False))
        pos = e
    out.append(html.escape(line[pos:], quote=False))
    return "".join(out)


def to_html(text: str) -> str:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").strip("\n").split("\n")
    return "<div>" + "<br>".join(convert_line(line) for line in lines) + "</div>"


def find_redirects(text: str) -> list[str]:
    return REDIRECT_RE.findall(text)


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--check"]
    if args:
        with open(args[0], "rb") as fh:
            data = fh.read().decode("utf-8-sig")
    else:
        data = sys.stdin.buffer.read().decode("utf-8-sig")
    if "--check" in argv:
        bad = find_redirects(data)
        if bad:
            print(f"FOUND {len(bad)} Google redirect link(s):")
            for b in bad:
                print("  " + b)
            return 1
        print("OK: no google.com/url links")
        return 0
    sys.stdout.buffer.write(to_html(data).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
