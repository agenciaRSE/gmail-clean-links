"""Tests: python -m unittest test_clean_links.py  (or python test_clean_links.py)."""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clean_links as cl  # noqa: E402

SCRIPT = os.path.join(HERE, "clean_links.py")
S = "<span>://</span>"
D = "<span>.</span>"


def conv(text: str) -> str:
    return cl.to_html(text)


def run(args, data: str):
    return subprocess.run([sys.executable, SCRIPT, *args], input=data.encode("utf-8"), capture_output=True)


class Urls(unittest.TestCase):
    def test_simple_url(self):
        self.assertEqual(conv("https://example.com/path"), f"<div>https{S}example{D}com/path</div>")

    def test_http_and_subdomains(self):
        self.assertEqual(conv("http://api.dev.example.com"), f"<div>http{S}api{D}dev{D}example{D}com</div>")

    def test_query_with_ampersand(self):
        self.assertEqual(
            conv("Open https://example.com/search?q=a&page=2#top now"),
            f"<div>Open https{S}example{D}com/search?q=a&amp;page=2#top now</div>",
        )

    def test_dots_in_path_are_kept(self):
        self.assertEqual(conv("https://example.com/v1.2/file.pdf"), f"<div>https{S}example{D}com/v1.2/file.pdf</div>")

    def test_port(self):
        self.assertEqual(conv("http://example.com:8080/x"), f"<div>http{S}example{D}com:8080/x</div>")

    def test_uppercase_scheme(self):
        self.assertEqual(conv("HTTPS://Example.COM"), f"<div>HTTPS{S}Example{D}COM</div>")

    def test_www_without_scheme(self):
        self.assertEqual(conv("See www.example.com/docs"), f"<div>See www{D}example{D}com/docs</div>")

    def test_www_with_query_only(self):
        self.assertEqual(conv("www.example.com?a=1"), f"<div>www{D}example{D}com?a=1</div>")


class TrailingPunctuation(unittest.TestCase):
    def test_each_mark(self):
        for mark in [".", ",", ";", ":", "!", "?"]:
            with self.subTest(mark=mark):
                self.assertEqual(conv(f"Go to https://example.com/a{mark}"), f"<div>Go to https{S}example{D}com/a{mark}</div>")

    def test_several_marks(self):
        self.assertEqual(conv("https://example.com/a)."), f"<div>https{S}example{D}com/a).</div>")

    def test_closing_bracket(self):
        self.assertEqual(conv("[https://example.com/a]"), f"<div>[https{S}example{D}com/a]</div>")

    def test_url_in_parentheses(self):
        self.assertEqual(conv("(see https://example.com/a)"), f"<div>(see https{S}example{D}com/a)</div>")

    def test_balanced_parentheses_stay_in_url(self):
        self.assertEqual(
            conv("https://example.com/wiki/Foo_(bar) is it"),
            f"<div>https{S}example{D}com/wiki/Foo_(bar) is it</div>",
        )

    def test_balanced_parentheses_inside_sentence_parentheses(self):
        self.assertEqual(
            conv("(https://example.com/wiki/Foo_(bar))."),
            f"<div>(https{S}example{D}com/wiki/Foo_(bar)).</div>",
        )

    def test_domain_with_final_dot(self):
        self.assertEqual(conv("Visit example.com."), f"<div>Visit example{D}com.</div>")


class BareDomains(unittest.TestCase):
    def test_bare_domain(self):
        self.assertEqual(conv("example.com is live"), f"<div>example{D}com is live</div>")

    def test_subdomain_and_country_tld(self):
        self.assertEqual(conv("shop.example.co.uk"), f"<div>shop{D}example{D}co{D}uk</div>")

    def test_domain_in_parentheses(self):
        self.assertEqual(conv("(example.org)"), f"<div>(example{D}org)</div>")

    def test_numbers_are_not_domains(self):
        self.assertEqual(conv("Version 1.2.3 costs 9.99"), "<div>Version 1.2.3 costs 9.99</div>")

    def test_plain_sentence_untouched(self):
        self.assertEqual(conv("Hi. All good, thanks."), "<div>Hi. All good, thanks.</div>")


class Emails(unittest.TestCase):
    def test_email_untouched(self):
        self.assertEqual(conv("Write to info@example.com today"), "<div>Write to info@example.com today</div>")

    def test_email_with_plus_and_subdomain(self):
        self.assertEqual(conv("a.b+tag@mail.example.org"), "<div>a.b+tag@mail.example.org</div>")

    def test_email_and_domain_on_same_line(self):
        self.assertEqual(
            conv("info@example.com or example.net"),
            f"<div>info@example.com or example{D}net</div>",
        )


class Escaping(unittest.TestCase):
    def test_lt_gt_amp(self):
        self.assertEqual(conv("a < b > c & d"), "<div>a &lt; b &gt; c &amp; d</div>")

    def test_html_is_not_injected(self):
        self.assertEqual(conv("<b>hi</b>"), "<div>&lt;b&gt;hi&lt;/b&gt;</div>")

    def test_url_followed_by_angle_bracket(self):
        self.assertEqual(conv("<https://example.com>"), f"<div>&lt;https{S}example{D}com&gt;</div>")

    def test_quotes_kept(self):
        self.assertEqual(conv('He said "ok"'), '<div>He said "ok"</div>')


class LineBreaks(unittest.TestCase):
    def test_lines_become_br(self):
        self.assertEqual(conv("one\ntwo"), "<div>one<br>two</div>")

    def test_crlf_and_blank_lines(self):
        self.assertEqual(conv("one\r\n\r\ntwo\r\n"), "<div>one<br><br>two</div>")

    def test_leading_and_trailing_newlines_trimmed(self):
        self.assertEqual(conv("\n\nhi\n\n"), "<div>hi</div>")

    def test_unicode(self):
        self.assertEqual(conv("Año ✓ example.es"), f"<div>Año ✓ example{D}es</div>")


class Cli(unittest.TestCase):
    def test_convert_stdin(self):
        r = run([], "https://example.com\n")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.decode("utf-8"), f"<div>https{S}example{D}com</div>")

    def test_convert_file_with_bom(self):
        path = os.path.join(HERE, "_tmp_body.txt")
        try:
            with open(path, "wb") as fh:
                fh.write("﻿example.com".encode("utf-8"))
            r = run([path], "")
            self.assertEqual(r.stdout.decode("utf-8"), f"<div>example{D}com</div>")
        finally:
            os.remove(path)

    def test_check_ok(self):
        r = run(["--check"], f"<div>https{S}example{D}com</div>")
        self.assertEqual(r.returncode, 0)
        self.assertIn("OK", r.stdout.decode())

    def test_check_finds_redirect(self):
        bad = '<a href="https://www.google.com/url?q=https://example.com&amp;source=gmail&amp;ust=1&amp;sa=E">x</a>'
        r = run(["--check"], bad)
        self.assertEqual(r.returncode, 1)
        self.assertIn("FOUND 1", r.stdout.decode())

    def test_check_finds_redirect_in_plain_text_and_json(self):
        data = '{"body": "see https://www.google.com/url?q=https://example.com\\u0026sa=E"}'
        self.assertEqual(len(cl.find_redirects(data)), 1)
        self.assertEqual(run(["--check"], data).returncode, 1)


if __name__ == "__main__":
    unittest.main()
