#!/usr/bin/env python3
"""
Build the whole site: landing page, playground, chapter pages, and the blog.

Everything the site needs is produced here, so the workflow is one command.
There are two kinds of page and each is built the way it should be:

* **Generated pages** -- the landing page and the playground's chapter pages -- come from
  Jinja templates in ``templates/``. Their content is structural (hero, card
  grids, one Sage cell per listing), and putting book code through a Markdown
  parser is what silently shredded a quarter of the cells before: CommonMark
  ends a raw-HTML block at the first blank line, and a quarter of the listings
  contain one.

* **Prose pages** -- the playground text and the blog posts -- are Markdown,
  rendered by pandoc, so footnotes, tables and smart quotes work normally.

Both share one definition of the chrome: ``templates/pandoc.html`` is a Jinja
template that renders *to* a pandoc template, so the topbar and footer exist
once rather than in two copies that drift.

Nothing that could go stale is typed in. Listing and chapter counts come from
``book_listings.json`` (itself generated from ``chapters/*.tex``), the page
count from the built PDF, and the posts from ``blog/`` beside this directory.

The book itself lives in another repository, so its checkout is passed in::

    python3 pages/build_site.py --source ../AppliedPQC site/
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

import art
import book
import dashboard
import i18n

from jinja2 import Environment, FileSystemLoader, StrictUndefined

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, "templates")
STYLES = os.path.join(HERE, "styles")
# The blog is this site's own content, so it sits beside pages/ rather than in
# the book checkout.
POSTS = os.path.join(os.path.dirname(HERE), "blog")
SOURCES = os.path.join(POSTS, "sources.json")

# Filled in from --source: the checkout of the book repository, which supplies
# the PDF and the listing data generated from its chapters.
ROOT = None
LISTINGS = None


def set_source(root):
    global ROOT, LISTINGS
    ROOT = os.path.abspath(root)
    LISTINGS = os.path.join(ROOT, "sage", "playground", "book_listings.json")

GH = "https://github.com/AppliedPQC"
SITE = "https://appliedpqc.io"
AWESOME_REPO = "awesome-pqc"


def awesome_pqc():
    """awesome-pqc's own numbers, for the card in the topbar.

    The star count is the one number worth showing: it is the project's
    social proof and the ask. Everything else on the card is static text, so
    a failed fetch only costs the count, never the page.
    """
    try:
        r = gh_api("/repos/AppliedPQC/%s" % AWESOME_REPO)
        return dict(name=AWESOME_REPO, url=r["html_url"], stars=r["stargazers_count"],
                    forks=r["forks_count"], description=r.get("description") or "")
    except Exception as exc:                       # noqa: BLE001 - the card degrades
        print("could not read %s from GitHub: %s" % (AWESOME_REPO, exc))
        return dict(name=AWESOME_REPO, url="%s/%s" % (GH, AWESOME_REPO),
                    stars=0, forks=0, description="")

BRAND = "Applied PQC"
HOME_TITLE = "Post-Quantum Cryptography: Where It Stands | Applied PQC"
HOME_OG_TITLE = "Post-quantum cryptography, where it actually stands"
HOME_DESC = ("Where post-quantum cryptography stands: NIST standards, the RFCs "
             "that carry them, the 2030 and 2035 deadlines, and what has shipped "
             "in TLS, SSH and blockchains.")
STATIC = os.path.join(HERE, "static")

HOME_CHECKED = (2026, 11, 7)


def checked_iso():
    return "%04d-%02d-%02d" % HOME_CHECKED


def home_ld(code, title, desc, page):
    url = SITE + "/" + page
    return {
        "@type": "WebPage", "@id": url + "#page", "url": url,
        "name": title, "description": desc,
        "inLanguage": "zh-Hans" if code == "zh" else "en",
        "isPartOf": {"@id": SITE + "/#website"},
        "publisher": {"@id": SITE + "/#org"},
        "dateModified": checked_iso(),
        "primaryImageOfPage": {"@type": "ImageObject", "url": SITE + "/og.png",
                               "width": 1200, "height": 630},
        "about": {"@type": "Thing", "name": "Post-quantum cryptography",
                  "sameAs": "https://en.wikipedia.org/wiki/Post-quantum_cryptography"},
        "isBasedOn": "https://github.com/AppliedPQC/awesome-pqc",
    }

# The site is about getting post-quantum cryptography deployed; the book is one
# of the things it publishes towards that.
SITE_DESC = ("Where post-quantum cryptography actually stands: what has shipped, "
             "what is still a draft, and what breaks when you deploy it. "
             "Byte-exact implementations of all four standards.")

BOOK_DESC = ("A book that builds post-quantum cryptography from the ground up, from "
             "lattices and Learning With Errors to byte-exact implementations of "
             "ML-KEM, ML-DSA, SLH-DSA and FN-DSA, and on to deployment.")
RAW = "https://raw.githubusercontent.com/AppliedPQC/AppliedPQC/main/sage/playground.py"
BOOT = ('import urllib.request\n'
        'exec(urllib.request.urlopen("%s").read())' % RAW)

env = Environment(loader=FileSystemLoader(TEMPLATES),
                  undefined=StrictUndefined,   # a typo'd variable fails the build
                  keep_trailing_newline=True)
env.globals["art"] = art.tile


def photo(key, kind, i=0):
    name = "photo-%s.webp" % key
    if not os.path.exists(os.path.join(STATIC, name)):
        return art.tile(kind, i)
    return ('<img class="art" src="%s" alt="" loading="lazy" decoding="async" '
                  'width="800" height="525">' % name)


env.globals["photo"] = photo


# Chapters get the drawing of whatever they are about, matched on the stem and
# falling back to the book tile so a new chapter never breaks the build.
CHAPTER_ART = (
    ("lattice", "lattice"), ("lll", "lattice"), ("svp", "lattice"),
    ("lwe", "lattice"), ("module", "lattice"), ("kyber", "lattice"),
    ("ntt", "ntt"), ("polynomial", "ntt"), ("circulant", "ntt"),
    ("convolution", "ntt"), ("dilithium", "ntt"),
    ("hash", "merkle"), ("sphincs", "merkle"), ("merkle", "merkle"),
    ("winternitz", "merkle"), ("slh", "merkle"),
    ("falcon", "gaussian"), ("gaussian", "gaussian"), ("sampl", "gaussian"),
    ("linear", "code"), ("basics", "code"), ("sage", "code"),
)


def chapter_art(stem):
    low = stem.lower()
    for key, kind in CHAPTER_ART:
        if key in low:
            return kind
    return "book"


def css(*names):
    return "\n".join(open(os.path.join(STYLES, n)).read() for n in names)


def pdf_pages(pdf):
    """Page count of the book, so the figure on the landing page is never typed.

    Read from the LaTeX log first: it is always present after a build and needs
    no extra tool. pdfinfo is a fallback for building the site without
    rebuilding the PDF -- it is not installed on the CI runner, and counting
    /Type /Page in the raw bytes does not work because those objects sit inside
    compressed object streams.
    """
    log = os.path.join(ROOT, "apqc.log")
    if os.path.exists(log):
        m = re.search(r"Output written on .*?\((\d+) pages",
                      open(log, errors="replace").read())
        if m:
            return int(m.group(1))
    try:
        out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
        m = re.search(r"^Pages:\s+(\d+)", out, re.M)
        if m:
            return int(m.group(1))
    except FileNotFoundError:
        pass
    return None


AUTHOR = re.compile(r"\\author\{(.*?)\}", re.S)


def authors():
    """The book's authors, read from its title page.

    Typed here, this list goes stale the moment the book gains an author -- and
    silently, because structured data has no visible rendering. It is the one
    piece of the landing page that was not derived from the source, and it was
    wrong: the book had three authors and the site named two.
    """
    m = AUTHOR.search(open(os.path.join(ROOT, "apqc.tex"), errors="replace").read())
    if not m:
        raise SystemExit("apqc.tex has no \\author{...}; the site takes the "
                         "author list from the book's title page")
    names = [n.strip() for n in re.split(r"\\and", m.group(1)) if n.strip()]
    if not names:
        raise SystemExit("apqc.tex has an empty \\author{...}")
    return [{"@type": "Person", "name": n} for n in names]


FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
def esc(t):
    """XML-escape prose going into the feed."""
    return (t.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;"))


RAW_REPO = "https://raw.githubusercontent.com/AppliedPQC/%s/main/%s"


# Figures in a sourced document are written as absolute raw.githubusercontent
# URLs, because the document has to render on GitHub as well as here. Serving
# them from there on this site would hand a third party the images: they could
# not be attributed to this domain, GitHub asks that raw content not be
# hotlinked, and every reader pays a second DNS lookup and TLS handshake for
# them. So they are fetched once at build time and rewritten to local paths.
# A figure may appear twice in one line, once as the image and once as the
# link a reader follows for the full-size copy, so every occurrence of the URL
# is rewritten rather than only the image syntax.
FIGURE = re.compile(r"https://raw\.githubusercontent\.com/[^)\s\"']+\.(?:png|jpg|jpeg|gif|svg|webp)")


def localise_images(body, dest, slug):
    """Copy a post's figures into the site and point the markdown at them.

    They go to `dest`, not the scratch build directory, which is removed at the
    end of a run: a figure written there is a figure the reader never sees.
    """
    for url in dict.fromkeys(FIGURE.findall(body)):     # de-duplicated, order kept
        name = "fig-%s-%s" % (slug, url.rsplit("/", 1)[-1])
        try:
            data = urllib.request.urlopen(url, timeout=30).read()
        except Exception as exc:                        # noqa: BLE001 - reported as-is
            raise SystemExit("could not fetch the figure %s\n%s" % (url, exc))
        open(os.path.join(dest, name), "wb").write(data)
        body = body.replace(url, name)
    return body

GH_API = "https://api.github.com"
NOT_CONTRIBUTORS = {"claude", "duanbing"}


def gh_api(path):
    request = urllib.request.Request(GH_API + path,
                                     headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
    return json.loads(body) if body.strip() else []


def contributors(dest):
    try:
        repos = [r["name"] for r in gh_api("/orgs/AppliedPQC/repos?per_page=100&type=public")
                 if not r["fork"] and not r["archived"]]
        commits, issues, avatar = {}, {}, {}

        def counted(user):
            login = user["login"]
            if (user.get("type") != "User" or login.endswith("[bot]")
                    or login.lower() in NOT_CONTRIBUTORS):
                return None
            avatar[login] = user["avatar_url"]
            return login

        for repo in sorted(repos):
            for c in gh_api("/repos/AppliedPQC/%s/contributors?per_page=100" % repo):
                login = counted(c)
                if login:
                    commits[login] = commits.get(login, 0) + c["contributions"]
            page = 1
            while True:
                batch = gh_api("/repos/AppliedPQC/%s/issues?state=all&per_page=100&page=%d"
                               % (repo, page))
                for issue in batch:
                    login = None if "pull_request" in issue else counted(issue["user"])
                    if login:
                        issues[login] = issues.get(login, 0) + 1
                if len(batch) < 100:
                    break
                page += 1
        people = []
        logins = set(commits) | set(issues)
        total = lambda l: commits.get(l, 0) + issues.get(l, 0)
        for login in sorted(logins, key=lambda l: (-total(l), l.lower())):
            name = gh_api("/users/%s" % login).get("name") or login
            image = "avatar-%s.png" % login.lower()
            sep = "&" if "?" in avatar[login] else "?"
            data = urllib.request.urlopen(avatar[login] + sep + "s=96", timeout=30).read()
            open(os.path.join(dest, image), "wb").write(data)
            people.append(dict(name=name, login=login, url="https://github.com/" + login,
                               image=image, commits=commits.get(login, 0),
                               issues=issues.get(login, 0)))
    except Exception as exc:
        raise SystemExit("could not read the contributors from GitHub\n%s" % exc)
    return people


def fetch_sourced(build, dest):
    """Posts whose text lives in another repository.

    The document is fetched at build time rather than copied here, so the
    original stays the single source and the two cannot drift. Its own top-level
    heading becomes the title; only the date and the index summary are held
    locally, since those are about presentation rather than content.
    """
    if not os.path.exists(SOURCES):
        return []
    out = []
    for e in json.load(open(SOURCES)):
        url = RAW_REPO % (e["repo"], e["path"])
        try:
            body = urllib.request.urlopen(url, timeout=30).read().decode()
        except Exception as exc:                       # noqa: BLE001 - reported as-is
            raise SystemExit("could not fetch %s\n%s\nThe blog sources a "
                             "document from another repository; check it is "
                             "still at that path." % (url, exc))
        m = re.search(r"^#\s+(.+)", body, re.M)
        if not m:
            raise SystemExit("%s has no top-level heading to use as a title" % url)
        title = m.group(1).strip()
        home = "https://github.com/AppliedPQC/%s" % e["repo"]
        note = ("*Originally published in [%s](%s/blob/main/%s), where it is "
                "maintained. This page renders that document.*\n\n"
                % (e["repo"], home, e["path"]))
        # Keep the heading first so the page leads with the title, then the note.
        body = body.replace(m.group(0), m.group(0) + "\n\n" + note, 1)
        body = localise_images(body, dest, e["slug"])
        if os.path.exists(os.path.join(STATIC, "photo-%s.webp" % e["slug"])):
            body = body.replace(note, note + '<img class="page-cover" src="photo-%s.webp" alt="" '
                                'width="800" height="525">\n\n' % e["slug"], 1)
        path = os.path.join(build, "sourced-%s.md" % e["slug"])
        open(path, "w").write(body)

        out.append(dict(title=title, date=e["date"], summary=e.get("summary", ""),
                        slug=e["slug"], path=path, source=home,
                        cat=e.get("cat", "research")))
    return out


def read_posts():
    """Posts written in this repository."""
    if not os.path.isdir(POSTS):
        return []
    out = []
    for f in sorted(os.listdir(POSTS)):
        if not f.endswith(".md") or f == "README.md":
            continue
        path = os.path.join(POSTS, f)
        m = FRONT.match(open(path).read())
        if not m:
            raise SystemExit("%s: missing the --- metadata block at the top" % path)
        meta = {}
        for line in m.group(1).split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        for required in ("title", "date"):
            if not meta.get(required):
                raise SystemExit("%s: metadata block has no %s" % (path, required))
        meta.setdefault("summary", "")
        meta["slug"] = f[:-3]
        meta["path"] = path
        out.append(meta)
    out.sort(key=lambda p: p["date"], reverse=True)
    return out


# A contents block earns its place on a long post and clutters a short one.
TOC_MIN_SECTIONS = 6


def pandoc(src, out, template, title, toc=False, description="", page="",
           ogtype="article", header=None, code="en", counterpart=True):
    ch = i18n.chrome(code, page, counterpart)
    cmd = ["pandoc", src, "--from=gfm+yaml_metadata_block", "--to=html5",
           "--standalone", "--mathjax", "--wrap=none", "--template=" + template,
           "--variable=pagetitle=" + title, "--variable=lang=" + ch["lang"],
           "--variable=description=" + description,
           "--variable=page=" + ch["page"], "--variable=ogtype=" + ogtype,
           "--variable=altpage=" + ch["alt"],
           "--output=" + out]
    if counterpart:
        cmd += ["--variable=enpage=" + ch["alternates"][0]["page"],
                "--variable=zhpage=" + ch["alternates"][1]["page"]]
    if toc:
        cmd += ["--toc", "--toc-depth=2"]
    # Raw, because --variable would escape the JSON-LD into nonsense.
    if header:
        cmd += ["--include-in-header=" + header]
    subprocess.run(cmd, check=True)


def wants_toc(path):
    """True when a post has enough top-level sections to be worth navigating."""
    n = len(re.findall(r"^##? ", open(path).read(), re.M))
    return n >= TOC_MIN_SECTIONS


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("dest", help="directory to write the site into")
    ap.add_argument("--source", required=True,
                    help="checkout of AppliedPQC/AppliedPQC")
    args = ap.parse_args()
    set_source(args.source)
    dest = os.path.abspath(args.dest)
    build = os.path.join(dest, "_build")
    os.makedirs(build, exist_ok=True)

    data = json.load(open(LISTINGS))
    chapters = data["chapters"]
    for c in chapters:
        c["art"] = chapter_art(c["stem"])
        c["slug"] = book.slug(c["stem"])[len("book-"):]
    n_listings = sum(len(c["listings"]) for c in chapters)
    posts = read_posts() + fetch_sourced(build, dest)
    posts.sort(key=lambda p: p["date"], reverse=True)

    # Icon, share image and their raster fallbacks. Committed rather than
    # generated here; see pages/make_brand_assets.py.
    for name in sorted(os.listdir(STATIC)):
        shutil.copyfile(os.path.join(STATIC, name), os.path.join(dest, name))

    # The book, and the alias some published links still use.
    for name in ("apqc.pdf", "main.pdf"):
        shutil.copyfile(os.path.join(ROOT, "apqc.pdf"), os.path.join(dest, name))
    pages = pdf_pages(os.path.join(dest, "apqc.pdf"))

    who = authors()
    people = contributors(dest)
    pqb = dashboard.all_chains()
    awesome = awesome_pqc()
    today = datetime.date.today()
    base = dict(gh=GH, site=SITE, css=css("site.css"), awesome=awesome)

    # --- landing page -----------------------------------------------------
    book_ld = json.dumps({"@context": "https://schema.org", "@graph": [{
        "@type": "WebSite", "@id": SITE + "/#website",
        "name": BRAND, "alternateName": "Applied Post-Quantum Cryptography",
        "url": SITE + "/", "description": SITE_DESC, "inLanguage": "en",
        "publisher": {"@id": SITE + "/#org"},
    }, {
        "@type": "Organization", "@id": SITE + "/#org",
        "name": BRAND, "url": SITE + "/",
        "logo": {"@type": "ImageObject", "url": SITE + "/icon-512.png",
                 "width": 512, "height": 512},
        "sameAs": ["https://x.com/AppliedPQC", GH],
    }, {
        "@type": "Book",
        "name": "Applied Post-Quantum Cryptography",
        "author": who,
        "description": BOOK_DESC, "inLanguage": "en",
        "url": SITE + "/book.html", "isAccessibleForFree": True,
        "numberOfPages": pages,
        "workExample": [{"@type": "Book", "bookFormat": "https://schema.org/EBook",
                         "encodingFormat": "text/html",
                         "url": SITE + "/book.html"},
                        {"@type": "Book", "bookFormat": "https://schema.org/EBook",
                         "encodingFormat": "application/pdf",
                         "url": SITE + "/apqc.pdf"}],
        "publisher": {"@id": SITE + "/#org"},
    }]}, separators=(",", ":"))
    zh_listings = os.path.join(ROOT, "sage", "playground", "book_listings.zh.json")
    zh_chapters = {c["stem"]: c for c in json.load(open(zh_listings))["chapters"]} \
        if os.path.exists(zh_listings) else {}

    def localised(code):
        """The chapters as a page in this language shows them."""
        if code == "en":
            return chapters
        out = []
        for c in chapters:
            z = zh_chapters.get(c["stem"])
            if not z:
                out.append(c)
                continue
            by_n = {l["n"]: l for l in z["listings"]}
            out.append(dict(c, title=z["title"], listings=[
                dict(l, **{k: by_n[l["n"]][k] for k in ("title", "intro", "note")
                           if l["n"] in by_n and (k != "note" or l["note"])})
                for l in c["listings"]]))
        return out

    book_chapters, book_warnings = book.build(
        ROOT, dest, build, env, base, css("site.css", "book.css"), chapters, i18n.chrome)
    for stem, text in sorted(book_warnings.items()):
        print("pandoc on %s:\n  %s" % (stem, text.replace("\n", "\n  ")))

    # book-code.html was a published URL before the pages merged.
    open(os.path.join(dest, "book-code.html"), "w").write(
        env.get_template("redirect.html").render(to="playground.html"))

    # Mermaid and Sage Cell are each loaded only if a post actually uses them,
    # so the blog does not pull a large module for nothing.
    bodies = [open(p["path"]).read() for p in posts]
    any_diagram = any("```mermaid" in b for b in bodies)
    any_sage = any('<div class="sage">' in b for b in bodies)
    any_math = any(re.search(r"```math|\$`|\$\$", b) for b in bodies)

    for lang in i18n.LANGS:
        code, pre = lang["code"], lang["prefix"]
        _ = i18n.gettext(code)
        l_chapters = localised(code)

        home_page = i18n.chrome(code, "index.html")["page"]
        ld = json.loads(book_ld) if code == "en" else {
            "@context": "https://schema.org", "@graph": []}
        ld["@graph"].insert(0, home_ld(code, _(HOME_TITLE), _(HOME_DESC), home_page))
        home_ctx = dict(base, **i18n.chrome(code, "index.html"), title=_(HOME_TITLE),
                        css=css("site.css", "home.css", "dashboard.css"),
                        main_class="home", here="home", people=people,
                        description=_(HOME_DESC),
                        og_type="website", og_title=_(HOME_OG_TITLE),
                        jsonld=json.dumps(ld, ensure_ascii=False, separators=(",", ":")),
                        fig=dashboard.figures(today), chains=dashboard.CHAINS, pqb=pqb,
                        tls=dashboard.TLS, standards_table=dashboard.STANDARDS,
                        protocols=dashboard.PROTOCOLS, deadlines=dashboard.DEADLINES,
                        shipped=dashboard.SHIPPED, coming=dashboard.COMING, today=dashboard.TODAY,
                        faq=dashboard.FAQ, ef_bn254=dashboard.EF_BN254, agility=dashboard.AGILITY,
                        stages=dashboard.LOOP, surfaces=dashboard.SURFACES, bip361=dashboard.BIP361,
                        stage_class=dashboard.STAGE_CLASS, inventory=dashboard.DEFI_PQ_INVENTORY,
                        check_chains=dashboard.CHECK_CHAINS, check_examples=dashboard.CHECK_EXAMPLES,
                        today_year=today.year,
                        days_left=max(0, (datetime.date(2031, 1, 1) - today).days),
                        checked=("%d年%d月%d日" % HOME_CHECKED if code == "zh"
                                 else datetime.date(*HOME_CHECKED).strftime("%-d %B %Y")))
        open(os.path.join(dest, pre + "index.html"), "w").write(
            env.get_template("dashboard.html").render(home_ctx))

        fig = home_ctx["fig"]
        trackers = [
            ("blockchains.html", _("Blockchains"), _("Blockchains"),
             _("The most exposed chain has shipped the least"),
             _("Bitcoin has the most value behind exposed public keys and the least shipped. "
               "%(n)d of %(of)d chains already let holders sign post-quantum on mainnet, and the "
               "Ethereum Foundation now says BN254 should be treated as insecure.")
             % dict(n=pqb["n_mainnet"], of=pqb["n_all"]),
             _("Blockchains and Post-Quantum Signatures: Who Has Shipped"),
             _("Every blockchain with public post-quantum work, from research to mainnet, ordered by how "
               "close its holders are to signing post-quantum, with the BN254 advisory and how much bitcoin "
               "sits behind exposed public keys.")),
            ("tls.html", "TLS", "TLS",
             _("Key exchange is on by default; certificates are next"),
             _("Hybrid ML-KEM key exchange ships on by default in browsers, operating systems and "
               "CDNs. Post-quantum certificates are the harder half: larger signatures, and a "
               "public PKI that is only starting to move."),
             _("Post-Quantum TLS: Key Exchange and Certificates"),
             _("Post-quantum key exchange and certificates in %d TLS stacks, default or "
               "supported, with the RFCs behind them.") % fig["n_tls"]),
            ("scanners.html", _("Scanners"), _("Scanners"),
             _("Scan your own code today"),
             _("Open-source scanners that find RSA and elliptic curves in your code and export a "
               "CBOM, ready to run now. Beside them, what we are building, and a contract check "
               "that runs in your browser."),
             _("Post-Quantum Scanners"),
             _("Open-source scanners that export a CBOM today, a contract check that runs in your "
               "browser, and the post-quantum tools AppliedPQC is building.")),
            ("contract-check.html", _("Contract check"), _("Contract check"),
             _("How exposed is your contract to a quantum computer?"),
             _("Paste a contract or account address. Your browser reads it from a public RPC node and "
               "rates its post-quantum risk: the elliptic-curve and pairing cryptography it relies on, "
               "whether its code can change, and whether the key that controls it is already exposed. "
               "Nothing is sent to us."),
             _("Post-Quantum Risk Check for Smart Contracts"),
             _("Paste an EVM contract or account address and get its post-quantum risk: ECDSA, BN254, "
               "BLS12-381, KZG and P-256 in its code, whether it can be upgraded, and whether its upgrade "
               "key's public key is on chain. Runs in your browser.")),
        ]
        for page, crumb, label, heading, lede, ttl, desc in trackers:
            open(os.path.join(dest, pre + page), "w").write(env.get_template(page).render(
                home_ctx, **i18n.chrome(code, page),
                title="%s — %s" % (ttl, BRAND), description=desc, og_title=ttl,
                og_type="website", jsonld=None, here=page[:-5],
                crumb=crumb, label=label, heading=heading, lede=lede))

        # --- chapter pages ------------------------------------------------
        tpl = env.get_template("chapter.html")
        for c in l_chapters:
            n_run = sum(1 for l in c["listings"] if l["runnable"])
            page = "playground-%s.html" % c["stem"]
            open(os.path.join(dest, pre + page), "w").write(
                tpl.render(base, **i18n.chrome(code, page),
                           title="%s — %s" % (c["title"], BRAND),
                           css=css("site.css", "playground.css"), main_class="",
                           here="playground", chapter=c, boot=BOOT, n_runnable=n_run,
                           description=_("Every code listing from %s, runnable in "
                                         "your browser: %d snippets, nothing to "
                                         "install.") % (c["title"], n_run),
                           og_type="article", og_title=c["title"], jsonld=None))

        # --- prose pages, via pandoc ---------------------------------------
        # One pandoc template per chrome variant, rendered from the same partials
        # the generated pages use.
        def pandoc_template(name, sagecell, extra_css, here, mermaid=False, math=False):
            path = os.path.join(build, pre + name)
            ch = i18n.chrome(code, "index.html")
            open(path, "w").write(env.get_template("pandoc.html").render(
                base, css=css("site.css", *extra_css), sagecell=sagecell,
                mermaid=mermaid, math=math, here=here, p=pre, _=_, lang=ch["lang"],
                alt_lang=ch["alt_lang"], alt_name=ch["alt_name"], awesome=awesome))
            return path

        play_tpl = pandoc_template("t-playground.html", True, ("playground.css",),
                                   "playground")

        # The playground is the single entry point for running code, so the
        # generated chapter table is appended to its prose.
        table = env.get_template("chapters_table.md").render(
            chapters=l_chapters, n_listings=n_listings, p=pre, _=_)
        merged = os.path.join(build, pre + "playground.md")
        prose = os.path.join(HERE, "playground.md" if code == "en"
                             else "playground.%s.md" % code)
        open(merged, "w").write(open(prose).read() + table)
        pandoc(merged, os.path.join(dest, pre + "playground.html"), play_tpl,
               _("Playground") + " — " + BRAND,
               description=_("Run all %d code listings from the book and the four "
                             "NIST reference implementations in your browser. "
                             "Nothing to install.") % n_listings,
               page="playground.html", ogtype="website", code=code)

        if code != "en":
            continue
        blog_tpl = pandoc_template("t-blog.html", any_sage, (), "blog",
                                   mermaid=any_diagram, math=any_math)
        for q in posts:
            page_url = "%s/blog-%s.html" % (SITE, q["slug"])
            post_ld = json.dumps({
                "@context": "https://schema.org", "@type": "BlogPosting",
                "headline": q["title"], "datePublished": q["date"],
                "dateModified": q["date"], "inLanguage": "en",
                "description": q.get("summary") or SITE_DESC,
                "url": page_url, "image": SITE + "/og.png",
                "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
                "author": who,
                "publisher": {"@id": SITE + "/#org"},
                "isAccessibleForFree": True,
            }, separators=(",", ":"), ensure_ascii=False)
            ld_file = os.path.join(build, "ld-%s.html" % q["slug"])
            open(ld_file, "w").write(
                '<script type="application/ld+json">%s</script>\n' % post_ld)
            pandoc(q["path"], os.path.join(dest, "blog-%s.html" % q["slug"]),
                   blog_tpl, "%s — %s" % (q["title"], BRAND),
                   toc=wants_toc(q["path"]),
                   description=q.get("summary") or SITE_DESC,
                   page="blog-%s.html" % q["slug"], ogtype="article",
                   header=ld_file, counterpart=False)
        index_md = os.path.join(build, "blog.md")
        open(index_md, "w").write(env.get_template("blog_index.md").render(
            posts=posts, p=pre, _=_))
        pandoc(index_md, os.path.join(dest, "blog.html"), blog_tpl,
               "Blog — " + BRAND,
               description="Notes and research from the Applied PQC project on "
                           "post-quantum migration.",
               page="blog.html", ogtype="website", counterpart=False)
    i18n.check()

    # Sitemap and robots, built from the files actually written rather than a
    # hand-kept list, so a new page cannot be left undiscoverable.
    urls = sorted(f for f in os.listdir(dest)
                  if f.endswith(".html") and f != "book-code.html")
    # lastmod only where a real date exists. Stamping every page with today's
    # date is the classic way to teach a crawler to ignore the field.
    post_dates = {"blog-%s.html" % q["slug"]: q["date"] for q in posts}
    post_dates["index.html"] = post_dates["zh-index.html"] = checked_iso()
    entries = []
    for f in urls:
        loc = SITE + "/" + ("" if f == "index.html" else f)
        g = f[3:] if f.startswith("zh-") else f
        prio = "1.0" if g == "index.html" else (
            "0.8" if g in ("playground.html", "blog.html", "book.html")
            or g.startswith(("blog-", "book-"))
            else "0.6")
        mod = ("<lastmod>%s</lastmod>" % post_dates[f]) if f in post_dates else ""
        entries.append("  <url><loc>%s</loc>%s<priority>%s</priority></url>"
                       % (loc, mod, prio))
    open(os.path.join(dest, "sitemap.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries) + "\n</urlset>\n")
    # Atom, because this audience subscribes rather than returns. Entries carry
    # the summary rather than the body: the post is the canonical copy and the
    # feed exists to say that one appeared, not to replace reading it.
    updated = max([q["date"] for q in posts], default="1970-01-01") + "T00:00:00Z"
    items = []
    for q in sorted(posts, key=lambda x: x["date"], reverse=True):
        url = "%s/blog-%s.html" % (SITE, q["slug"])
        items.append(
            "  <entry>\n"
            "    <title>%s</title>\n"
            '    <link href="%s"/>\n'
            "    <id>%s</id>\n"
            "    <updated>%sT00:00:00Z</updated>\n"
            "    <summary>%s</summary>\n"
            "  </entry>" % (esc(q["title"]), url, url, q["date"], esc(q.get("summary", ""))))
    open(os.path.join(dest, "feed.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">\n'
        "  <title>%s</title>\n"
        '  <link href="%s/"/>\n'
        '  <link rel="self" href="%s/feed.xml"/>\n'
        "  <id>%s/</id>\n"
        "  <updated>%s</updated>\n"
        "  <subtitle>%s</subtitle>\n%s\n</feed>\n"
        % (esc(BRAND), SITE, SITE, SITE, updated, esc(SITE_DESC), "\n".join(items)))

    open(os.path.join(dest, "site.webmanifest"), "w").write(json.dumps({
        "name": "Applied PQC",
        "short_name": "Applied PQC",
        "description": SITE_DESC,
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0e1c28",
        "theme_color": "#0e1c28",
        "icons": [
            {"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml"},
            {"src": "/icon-180.png", "sizes": "180x180", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }, indent=1) + "\n")

    open(os.path.join(dest, "robots.txt"), "w").write(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE)

    open(os.path.join(dest, ".nojekyll"), "w").close()
    shutil.rmtree(build)

    print("contributors: %s" % ", ".join("%s (%d/%d)" % (q["login"], q["commits"], q["issues"]) for q in people))
    print("landing page: %d listings, %d chapters, %s"
          % (n_listings, len(chapters), "%d pages" % pages if pages else "no PDF"))
    print("chapter pages: %d" % len(chapters))
    print("book: %d chapters online" % len(book_chapters))
    print("blog: %d post(s)" % len(posts))


if __name__ == "__main__":
    main()
