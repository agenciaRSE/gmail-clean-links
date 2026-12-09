# ✉️ Gmail Clean Links

**A skill for Claude Code and Claude Desktop: emails that Claude writes with the Gmail connector keep their URLs exactly as you wrote them, without `google.com/url?q=` redirects.**

[English](#why) · [Español](#-en-español) · [Website](https://agenciarse.com/en/claude-skills/gmail-clean-links/)

## Why

The Gmail connector (`create_draft`, `update_draft`, `reply`, `send_message`) turns every URL or domain it recognises into a link, and stores that link as a Google redirect:

```text
https://www.google.com/url?q=https://app.example.com/login&source=gmail&ust=1765300000000000&sa=E
```

- With `body` (plain text), the redirect is written **into the text** the recipient reads.
- With `htmlBody`, it also rewrites your own `<a href>` and the URLs inside a `<span>`.
- The `ust` parameter expires, and after that Google shows a "Redirect notice" page instead of your site.

A client gets an email full of long Google URLs that look like phishing. Not the impression you want.

## Before and after

You ask Claude: "Draft an email to the client with the login link and the docs."

Without the skill, the draft says:

> You can log in at https://www.google.com/url?q=https://app.example.com/login&source=gmail&ust=1765300000000000&sa=E and the docs are at https://www.google.com/url?q=http://docs.example.com&source=gmail&ust=1765300000000000&sa=E

With the skill, the draft says, and the recipient gets a normal clickable link:

> You can log in at https://app.example.com/login and the docs are at docs.example.com

## How it works

The only trick that works: split each URL with `<span>` at `://` and at every dot of the host. Gmail no longer recognises it as a link, and the text looks exactly the same.

```html
https<span>://</span>app<span>.</span>example<span>.</span>com/login
```

An invisible character such as the word joiner (U+2060) does not work: Gmail strips it.

The skill tells Claude to write the email as plain text, convert it with `scripts/clean_links.py`, send it as `htmlBody` (never `body`) and then read the draft back and check it with `--check`.

- **URLs** with `http://`, `https://` or `www.`, with ports, paths, queries (`&` escaped) and fragments.
- **Bare domains** such as `example.com` or `shop.example.co.uk`.
- **Email addresses** stay as they are: Gmail makes them `mailto:` links, without a redirect.
- **Punctuation** that ends the sentence (`. , ; : ! ? ) ]`) stays outside the URL, unless a bracket is balanced inside it (`/wiki/Foo_(bar)`).
- **Safe HTML**: `<`, `>` and `&` are escaped, line breaks become `<br>`. Nothing else is added.
- **Check mode**: `--check` exits with code 1 and lists every `google.com/url` link left in a draft.

## Install

### Claude Code

As a plugin:

```text
/plugin marketplace add agenciaRSE/gmail-clean-links
/plugin install gmail-clean-links@gmail-clean-links
```

Or copy `skills/gmail-clean-links` into `~/.claude/skills/`.

Claude loads the skill on its own whenever it drafts or sends an email with a URL. To make sure it never forgets, add one line to your `~/.claude/CLAUDE.md`:

```text
Every Gmail draft or email sent with the Gmail connector that contains URLs or domains goes through the gmail-clean-links skill.
```

### Claude Desktop and claude.ai

Download `gmail-clean-links.zip` from the [latest release](https://github.com/agenciaRSE/gmail-clean-links/releases/latest) and upload it in **Settings → Capabilities → Skills**. The script needs Python 3.9 or later, which the Code tab and Claude's code execution already have.

## Use it by hand

```bash
python skills/gmail-clean-links/scripts/clean_links.py body.txt > body.html
python skills/gmail-clean-links/scripts/clean_links.py --check draft.txt
```

Tests, with no dependencies:

```bash
cd skills/gmail-clean-links/scripts && python -m unittest test_clean_links
```

## Limits

- **No linked text**: an `<a href>` with its own text ("Open the dashboard") always gets the redirect. Put the full URL on its own line.
- **Not clickable in the draft**: a split URL is plain text while you edit it. Once received, Gmail shows it as a normal clickable link to the real URL, without the redirect.
## Requirements and privacy

- Python 3.9+, standard library only. No network calls, no dependencies.
- The script only reads the text you give it and prints HTML.

## FAQ

**Why not just send plain text?**
Plain text is exactly where the connector writes the redirect into the email. Only `htmlBody` with split URLs stays clean.

**Will Google fix this?**
Maybe. When the connector stops adding redirects, the `--check` step will keep passing and the skill will still produce correct emails.

**Is it free?**
Yes. Open source under the MIT licence.

---

## 🇪🇸 En español

**Una skill para Claude Code y Claude Desktop: los correos que Claude escribe con el conector de Gmail llevan las URLs tal cual las escribiste, sin redirecciones `google.com/url?q=`.**

El conector de Gmail (`create_draft`, `update_draft`, `reply`, `send_message`) convierte cualquier URL o dominio que reconoce en un enlace de redirección de Google (`https://www.google.com/url?q=…&source=gmail&ust=…&sa=E`). Con `body` la redirección queda escrita en el texto que lee el destinatario; con `htmlBody` reescribe también tus `<a href>` y lo que va dentro de un `<span>`. El `ust` caduca, y después Google muestra una página de «Aviso de redirección».

Antes, el borrador decía:

> Puedes entrar en https://www.google.com/url?q=https://app.example.com/login&source=gmail&ust=1765300000000000&sa=E

Con la skill dice:

> Puedes entrar en https://app.example.com/login

Lo único que funciona es partir cada URL con `<span>` en `://` y en cada punto del dominio (`https<span>://</span>app<span>.</span>example<span>.</span>com/login`). Gmail deja de reconocerla y el texto se ve igual. Un carácter invisible (word joiner, U+2060) no sirve: Gmail lo quita.

- Claude escribe el correo en texto plano, lo convierte con `scripts/clean_links.py` y lo manda en `htmlBody`, nunca en `body`.
- Parte URLs, `www.` y dominios sueltos; deja los correos como están; saca la puntuación final de la URL; escapa `<`, `>` y `&`, y pasa los saltos de línea a `<br>`.
- Después lee el borrador y lo comprueba con `--check`, que falla si queda algún `google.com/url`.
- Límites: no se puede enlazar un texto (`<a href>` siempre sale con redirección) y la URL partida no es clicable en el borrador, pero sí al recibirla: Gmail la muestra como un enlace normal a la URL real, sin redirección.

**Instalación en Claude Code:** `/plugin marketplace add agenciaRSE/gmail-clean-links` y después `/plugin install gmail-clean-links@gmail-clean-links`. También puedes copiar `skills/gmail-clean-links` en `~/.claude/skills/`.

**Instalación en Claude Desktop y claude.ai:** descarga `gmail-clean-links.zip` de la [última versión](https://github.com/agenciaRSE/gmail-clean-links/releases/latest) y súbelo en **Ajustes → Capacidades → Skills**.

Más información en [agenciarse.com](https://agenciarse.com/skills-claude/gmail-clean-links/).

Hecho por [AGENCIA RSE](https://agenciarse.com). Licencia MIT.
