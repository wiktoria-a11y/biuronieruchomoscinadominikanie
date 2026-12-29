"""SEO build for Wiktoria Seipolt's site (runs at publish time, on both domains).

The repo is never changed: this script only transforms the copy that gets published.

What it does
- Main domain for SEO: dom-inikana-nieruchomosci.com (canonical, hreflang, sitemap).
- Every main page in 3 languages with its own URL: /page.html (pl), /es/page.html, /en/page.html.
- One static page per property and language: /oferta/<slug>.html, /es/propiedad/<slug>.html, /en/property/<slug>.html.
- Pages are prerendered in headless Chrome, so search engines get the full HTML
  (text, headings, links, images). The page JS still runs in the browser and re-renders it.
- Title, description, Open Graph and JSON-LD (RealEstateAgent, WebSite, RealEstateListing,
  BlogPosting, BreadcrumbList) per page and language.
- Blog index in 3 languages with a list of links to every article; Villa Altamar in 3 languages.
- AEI logo PNG -> WebP; sitemap.xml and robots.txt.

Usage: python3 seo.py <site_dir>
"""
import datetime, functools, hashlib, html, http.server, json, os, re, socketserver, subprocess, sys, threading, unicodedata

NEW = 'https://dom-inikana-nieruchomosci.com'
OLD = re.compile(r'https?://(?:www\.)?biuronieruchomoscinadominikanie\.com')
LANGS = ['pl', 'es', 'en']
LOCALE = {'pl': 'pl_PL', 'es': 'es_ES', 'en': 'en_US'}
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')


# ---------------------------------------------------------------- deps
def ensure_deps():
    try:
        import playwright  # noqa
        return
    except ImportError:
        pass
    if os.environ.get('WS_SEO_REEXEC'):
        sys.exit('playwright could not be installed')
    for extra in ([], ['--break-system-packages'], ['--user', '--break-system-packages']):
        r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', 'playwright', 'pillow'] + extra)
        if r.returncode == 0:
            break
    os.environ['WS_SEO_REEXEC'] = '1'
    os.execv(sys.executable, [sys.executable] + sys.argv)


# ---------------------------------------------------------------- helpers
def P(*a):
    return os.path.join(ROOT, *a)


def rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def wr(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def pre(l):
    return '/' if l == 'pl' else '/%s/' % l


def esc(s):
    return html.escape(s or '', quote=True)


def slugify(s):
    s = s.replace('ł', 'l').replace('Ł', 'L')
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s).strip('-').lower()
    return s or 'oferta'


def clip(s, n=158):
    s = re.sub(r'\s+', ' ', s or '').strip()
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(' ', 1)[0].rstrip(',;:·–- ')
    return cut + '…'


def all_html():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if not d.startswith('.')]
        for f in fn:
            if f.endswith('.html'):
                yield os.path.join(dp, f)


def ldjson(graph):
    return '<script type="application/ld+json">%s</script>' % json.dumps(
        {'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')


HEAD_DROP = [
    r'<title>.*?</title>\s*',
    r'<meta[^>]+name=["\']description["\'][^>]*>\s*',
    r'<meta[^>]+name=["\']robots["\'][^>]*>\s*',
    r'<meta[^>]+property=["\']og:(?:title|description|url|locale|image|type|site_name)["\'][^>]*>\s*',
    r'<meta[^>]+name=["\']twitter:card["\'][^>]*>\s*',
    r'<link[^>]+rel=["\']canonical["\'][^>]*>\s*',
    r'<link[^>]+hreflang=[^>]*>\s*',
    r'<script type="application/ld\+json">.*?</script>\s*',
]


def set_head(s, lang, title, desc, url, alts, image, graph, robots=None, og_type='website'):
    s = re.sub(r'<html[^>]*>', '<html lang="%s">' % lang, s, count=1)
    for pat in HEAD_DROP:
        s = re.sub(pat, '', s, flags=re.S | re.I)
    tags = ['<title>%s</title>' % esc(title),
            '<meta name="description" content="%s">' % esc(desc)]
    if robots:
        tags.append('<meta name="robots" content="%s">' % robots)
    if url:
        tags.append('<link rel="canonical" href="%s">' % url)
    for l, u in (alts or {}).items():
        tags.append('<link rel="alternate" hreflang="%s" href="%s">' % (l, u))
    if alts and 'pl' in alts:
        tags.append('<link rel="alternate" hreflang="x-default" href="%s">' % alts['pl'])
    tags += ['<meta property="og:type" content="%s">' % og_type,
             '<meta property="og:title" content="%s">' % esc(title),
             '<meta property="og:description" content="%s">' % esc(desc),
             '<meta property="og:locale" content="%s">' % LOCALE[lang],
             '<meta property="og:site_name" content="Wiktoria Seipolt – Blue Caribbean Properties">']
    if url:
        tags.append('<meta property="og:url" content="%s">' % url)
    if image:
        tags.append('<meta property="og:image" content="%s">' % image)
    tags.append('<meta name="twitter:card" content="summary_large_image">')
    if graph:
        tags.append(ldjson(graph))
    return s.replace('</head>', '\n'.join(tags) + '\n</head>', 1)


def absimg(u):
    if not u:
        return NEW + '/img/e8256e051239.jpg'
    if u.startswith('http'):
        return u
    u = u.lstrip('/')
    if u.endswith('.webp'):
        for ext in ('.jpg', '.jpeg', '.png'):
            if os.path.exists(P(u[:-5] + ext)):
                u = u[:-5] + ext
                break
    return NEW + '/' + u


# ---------------------------------------------------------------- static data
AGENT_ID = NEW + '/#agent'
AGENT = {
    '@type': 'RealEstateAgent', '@id': AGENT_ID, 'name': 'Wiktoria Seipolt',
    'url': NEW + '/', 'image': NEW + '/img/e8256e051239.jpg', 'logo': NEW + '/img/e8256e051239.jpg',
    'telephone': '+1-829-420-2925',
    'address': {'@type': 'PostalAddress', 'addressLocality': 'Bávaro, Punta Cana',
                'addressRegion': 'La Altagracia', 'addressCountry': 'DO'},
    'areaServed': ['Punta Cana', 'Bávaro', 'Cap Cana', 'Bayahibe', 'Dominicus', 'Las Terrenas',
                   {'@type': 'Country', 'name': 'Dominican Republic'}],
    'knowsLanguage': ['pl', 'es', 'en'],
    'memberOf': {'@type': 'Organization', 'name': 'Asociación de Agentes y Empresas Inmobiliarias (AEI)',
                 'url': 'https://aei.com.do'},
    'parentOrganization': {'@type': 'Organization', 'name': 'Blue Caribbean Properties',
                           'url': 'https://bluecaribbeanproperties.com'},
    'sameAs': ['https://www.instagram.com/wiktorias_bluecaribbeanp/',
               'https://www.facebook.com/WiktoriaSeipolt/',
               'https://www.linkedin.com/in/wiktoria-seipolt-778129293/',
               'https://www.youtube.com/@DominikanaPoPolsku'],
}


PAGES = {  # file -> page prop used by app.js
    'index.html': 'home', 'propiedades.html': 'properties', 'oferty.html': 'listings',
    'o-mnie.html': 'about', 'uslugi.html': 'services', 'opinie.html': 'reviews', 'kontakt.html': 'contact',
}
HOME_NAME = {'pl': 'Strona główna', 'es': 'Inicio', 'en': 'Home'}
META = {
    'pl': {
        'home': ('Nieruchomości na Dominikanie – Wiktoria Seipolt | Punta Cana, Cap Cana',
                 'Kupno nieruchomości na Dominikanie z polską doradczynią. Apartamenty, wille i działki w Punta Cana, Bávaro, Cap Cana i Bayahibe. Członek AEI, obsługa po polsku.'),
        'properties': ('Nieruchomości na sprzedaż na Dominikanie – apartamenty, wille, działki',
                       'Apartamenty, wille, domy i działki na sprzedaż w Punta Cana, Bávaro, Cap Cana, Bayahibe i Las Terrenas. Ceny w USD, pełna obsługa po polsku.'),
        'listings': ('Wybrane oferty nieruchomości na Dominikanie – Wiktoria Seipolt',
                     'Nieruchomości, które osobiście wybrałam i polecam: sprawdzone apartamenty, wille i działki na Dominikanie, gotowe i w budowie.'),
        'about': ('O mnie – Wiktoria Seipolt, polska doradczyni nieruchomości na Dominikanie',
                  'Polka mieszkająca na Dominikanie od 2011 roku. Certyfikowana doradczyni ds. nieruchomości w Blue Caribbean Properties, członek AEI. Mówię po polsku, hiszpańsku i angielsku.'),
        'services': ('Usługi – zakup, inwestycja i sprzedaż nieruchomości na Dominikanie',
                     'Pomagam kupić, zainwestować i sprzedać nieruchomość na Dominikanie: wybór ofert, wizyty, negocjacje, współpraca z prawnikami i pomoc po zakupie.'),
        'reviews': ('Opinie klientów – Wiktoria Seipolt, nieruchomości na Dominikanie',
                    'Prawdziwe opinie klientów z Google i Facebooka o współpracy z Wiktorią Seipolt przy zakupie nieruchomości na Dominikanie.'),
        'contact': ('Kontakt – Wiktoria Seipolt | WhatsApp +1 829 420 2925',
                    'Napisz lub zadzwoń: WhatsApp +1 829 420 2925, e-mail i media społecznościowe. Bávaro, Punta Cana. Odpowiadam po polsku, hiszpańsku i angielsku.'),
        'blog': ('Blog o Dominikanie – rynek nieruchomości, inwestycje i życie',
                 'Wiadomości z rynku nieruchomości, prawo, gospodarka i miejsca warte odwiedzenia na Dominikanie. Pisze Wiktoria Seipolt, doradczyni nieruchomości w Punta Cana.'),
        'villa': ('Villa Altamar – luksusowa willa w Cap Cana | Wiktoria Seipolt',
                  'Luksusowa willa z 5 sypialniami i prywatnym basenem w Cap Cana, zaprojektowana przez architekta José Daniela Terána. US$1 999 999. Odbiór za 18 miesięcy.'),
    },
    'es': {
        'home': ('Bienes raíces en República Dominicana – Wiktoria Seipolt | Punta Cana',
                 'Compra tu propiedad en República Dominicana con una asesora certificada. Apartamentos, villas y terrenos en Punta Cana, Bávaro, Cap Cana y Bayahibe. Miembro de AEI.'),
        'properties': ('Propiedades en venta en República Dominicana – apartamentos y villas',
                       'Apartamentos, villas, casas y terrenos en venta en Punta Cana, Bávaro, Cap Cana, Bayahibe y Las Terrenas. Precios en USD y acompañamiento en todo el proceso.'),
        'listings': ('Mi selección de propiedades en República Dominicana – Wiktoria Seipolt',
                     'Propiedades que he elegido personalmente y recomiendo: apartamentos, villas y terrenos en República Dominicana, listos para entrega y en construcción.'),
        'about': ('Sobre mí – Wiktoria Seipolt, asesora inmobiliaria en Punta Cana',
                  'Polaca residente en República Dominicana desde 2011. Asesora inmobiliaria certificada en Blue Caribbean Properties y miembro de AEI. Hablo español, inglés y polaco.'),
        'services': ('Servicios – compra, inversión y venta de propiedades en República Dominicana',
                     'Te ayudo a comprar, invertir y vender tu propiedad en República Dominicana: selección, visitas, negociación, coordinación con abogados y apoyo después de la compra.'),
        'reviews': ('Opiniones de clientes – Wiktoria Seipolt, bienes raíces en Punta Cana',
                    'Opiniones reales de clientes en Google y Facebook sobre su experiencia comprando propiedades en República Dominicana con Wiktoria Seipolt.'),
        'contact': ('Contacto – Wiktoria Seipolt | WhatsApp +1 829 420 2925',
                    'Escríbeme o llámame: WhatsApp +1 829 420 2925, correo y redes sociales. Bávaro, Punta Cana. Atiendo en español, inglés y polaco.'),
        'blog': ('Blog de República Dominicana – mercado inmobiliario, inversión y vida',
                 'Noticias del mercado inmobiliario, leyes, economía y lugares para visitar en República Dominicana. Escrito por Wiktoria Seipolt, asesora inmobiliaria en Punta Cana.'),
        'villa': ('Villa Altamar – villa de lujo en Cap Cana | Wiktoria Seipolt',
                  'Villa de lujo con 5 habitaciones y piscina privada en Cap Cana, diseñada por el arquitecto José Daniel Terán. US$1,999,999. Entrega en 18 meses.'),
    },
    'en': {
        'home': ('Dominican Republic Real Estate – Wiktoria Seipolt | Punta Cana, Cap Cana',
                 'Buy property in the Dominican Republic with a certified advisor. Apartments, villas and land in Punta Cana, Bávaro, Cap Cana and Bayahibe. AEI member.'),
        'properties': ('Properties for sale in the Dominican Republic – apartments, villas, land',
                       'Apartments, villas, homes and land for sale in Punta Cana, Bávaro, Cap Cana, Bayahibe and Las Terrenas. Prices in USD, with guidance through the whole process.'),
        'listings': ('My selected properties in the Dominican Republic – Wiktoria Seipolt',
                     'Properties I have personally selected and recommend: apartments, villas and land in the Dominican Republic, ready to move in and under construction.'),
        'about': ('About me – Wiktoria Seipolt, real estate advisor in Punta Cana',
                  'Polish-born and living in the Dominican Republic since 2011. Certified real estate advisor at Blue Caribbean Properties and AEI member. I speak English, Spanish and Polish.'),
        'services': ('Services – buying, investing and selling property in the Dominican Republic',
                     'I help you buy, invest in and sell property in the Dominican Republic: shortlisting, viewings, negotiation, coordination with lawyers and support after the purchase.'),
        'reviews': ('Client reviews – Wiktoria Seipolt, Punta Cana real estate',
                    'Real client reviews from Google and Facebook about buying property in the Dominican Republic with Wiktoria Seipolt.'),
        'contact': ('Contact – Wiktoria Seipolt | WhatsApp +1 829 420 2925',
                    'Message or call me: WhatsApp +1 829 420 2925, email and social media. Bávaro, Punta Cana. I reply in English, Spanish and Polish.'),
        'blog': ('Dominican Republic blog – real estate market, investment and living',
                 'Real estate market news, laws, economy and places to visit in the Dominican Republic. Written by Wiktoria Seipolt, real estate advisor in Punta Cana.'),
        'villa': ('Villa Altamar – luxury villa in Cap Cana | Wiktoria Seipolt',
                  'Luxury 5-bedroom villa with a private pool in Cap Cana, designed by architect José Daniel Terán. US$1,999,999. Delivery in 18 months.'),
    },
}
PRICE_ON_REQ = {'pl': 'cena na zapytanie', 'es': 'precio a consultar', 'en': 'price on request'}
PROP_DIR = {'pl': 'oferta', 'es': 'propiedad', 'en': 'property'}
BLOG_ARCH = {'pl': 'Wszystkie artykuły', 'es': 'Todos los artículos', 'en': 'All articles'}
MONTHS = {
    'pl': ['sty', 'lut', 'mar', 'kwi', 'maj', 'cze', 'lip', 'sie', 'wrz', 'paź', 'lis', 'gru'],
    'es': ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'],
    'en': ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'],
}

LLMS = """# Wiktoria Seipolt – Nieruchomości na Dominikanie / Real estate in the Dominican Republic

> Wiktoria Seipolt is a certified real estate advisor at Blue Caribbean Properties in Bávaro, Punta Cana (Dominican Republic), AEI member, living in the country since 2011. She helps clients buy, invest in and sell apartments, villas, homes and land in Punta Cana, Bávaro, Cap Cana, Bayahibe/Dominicus and Las Terrenas, in Polish, Spanish and English. WhatsApp: +1 829 420 2925.

## Main pages
- [Home (Polski)]({NEW}/): nieruchomości na Dominikanie
- [Inicio (Español)]({NEW}/es/): bienes raíces en República Dominicana
- [Home (English)]({NEW}/en/): Dominican Republic real estate
- [Properties for sale]({NEW}/en/propiedades.html) · [Propiedades]({NEW}/es/propiedades.html) · [Nieruchomości]({NEW}/propiedades.html)
- [About Wiktoria]({NEW}/en/o-mnie.html) · [Services]({NEW}/en/uslugi.html) · [Reviews]({NEW}/en/opinie.html) · [Contact]({NEW}/en/kontakt.html)
- [Villa Altamar, Cap Cana]({NEW}/en/villa-altamar/)

## Blog
- [Blog (Polski)]({NEW}/blog.html) · [Blog (Español)]({NEW}/es/blog.html) · [Blog (English)]({NEW}/en/blog.html): real estate market, laws, economy and places to visit in the Dominican Republic

## Full list of pages
- [Sitemap]({NEW}/sitemap.xml)
"""


WS_NAV = r"""/* Language URLs + static property URLs (added at publish time by .github/seo/seo.py) */
(function () {
  var L = window.__wsLang, A = window.__wsAlt || {}, U = window.__wsProps || [];
  var q = new URLSearchParams(location.search).get('lang');
  if (q && q !== L && A[q]) { location.replace(A[q] + location.hash); return; }
  try { localStorage.setItem('ws_lang', L); } catch (e) {}
  window.__wsPropUrl = function (i) { return U[i] || ('/detalle.html?id=' + i); };
  var orig = DCLogic.prototype.setState;
  DCLogic.prototype.setState = function (p) {
    if (p && p.lang && p.lang !== L && A[p.lang]) {
      try { localStorage.setItem('ws_lang', p.lang); } catch (e) {}
      location.href = A[p.lang];
      return;
    }
    return orig.apply(this, arguments);
  };
})();
"""


# ---------------------------------------------------------------- steps
def step_old_domain():
    for f in all_html():
        s = rd(f)
        n = OLD.sub(NEW, s)
        if n != s:
            wr(f, n)


def step_webp():
    """Every JPG/PNG in img/ -> WebP (originals kept for social previews); references rewritten."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return
    d = P('img')
    if not os.path.isdir(d):
        return
    done = set()
    for f in os.listdir(d):
        base, ext = os.path.splitext(f)
        if ext.lower() not in ('.jpg', '.jpeg', '.png'):
            continue
        src, dst = os.path.join(d, f), os.path.join(d, base + '.webp')
        try:
            if not os.path.exists(dst):
                im = ImageOps.exif_transpose(Image.open(src))
                im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
                im.thumbnail((1920, 1920))
                im.save(dst, 'WEBP', quality=80, method=4)
                if os.path.getsize(dst) >= os.path.getsize(src):
                    os.remove(dst)
                    continue
            done.add(f)
        except Exception as e:
            print('webp skip', f, e)
    if not done:
        return
    pat = re.compile(r'((?<![\w/-])/?img/)([A-Za-z0-9_.-]+?\.(?:jpe?g|png))\b', re.I)

    def rep(m):
        f = m.group(2)
        return m.group(1) + os.path.splitext(f)[0] + '.webp' if f in done else m.group(0)
    for f in list(all_html()) + [P('app.js'), P('style.css')]:
        if not os.path.exists(f):
            continue
        s = rd(f)
        n = pat.sub(rep, s)
        if n != s:
            wr(f, n)
    print('WebP:', len(done), 'images')
    hero = os.path.join(d, 'miches-hero.jpg')
    if os.path.exists(hero):
        im = ImageOps.exif_transpose(Image.open(hero)).convert('RGB')
        im.thumbnail((800, 800))
        im.save(os.path.join(d, 'miches-hero-800.webp'), 'WEBP', quality=78, method=4)
    css = P('style.css')
    if os.path.exists(css) and 'ws-cv' not in rd(css):
        wr(css, rd(css) + '\n/* ws-cv: draw off-screen sections only when needed (speed) */\n'
           '.osvc,#inspire,#process,#reviews{content-visibility:auto;contain-intrinsic-size:auto 900px}\n')


def absolutize(s, base='/'):
    s = re.sub(r'(["\'(])img/', r'\1%simg/' % base, s)
    s = re.sub(r'(["\'(])fonts/', r'\1%sfonts/' % base, s)
    return s


def step_appjs():
    s = rd(P('app.js'))
    s = absolutize(s)
    old = "const hrefOf = (p) => 'detalle.html?id=' + P.indexOf(p);"
    if old not in s:
        raise SystemExit('app.js: hrefOf not found – update seo.py')
    s = s.replace(old, "const hrefOf = (p) => (window.__wsPropUrl ? window.__wsPropUrl(P.indexOf(p)) : 'detalle.html?id=' + P.indexOf(p));")
    wr(P('app.js'), s)
    wr(P('ws-nav.js'), WS_NAV)
    m = re.search(r'const P = (\[.*?\]);\s*const lang', s, re.S)
    props = json.loads(m.group(1))
    return props, hashlib.md5(s.encode()).hexdigest()[:8]


def prop_urls(props):
    urls = {}
    for l in LANGS:
        seen, lst = set(), []
        for i, p in enumerate(props):
            sl = slugify(p['n'][l])
            if sl in seen:
                sl = slugify(p['n'][l] + ' ' + p['loc'])
            if sl in seen:
                sl = '%s-%d' % (sl, i)
            seen.add(sl)
            lst.append('%s%s/%s.html' % (pre(l), PROP_DIR[l], sl))
        urls[l] = lst
    return urls


def dc_page(src, lang, page, pid, alts_path, prop_list, appv):
    """Generic DC page for one language (head is finished later)."""
    s = absolutize(src)
    s = re.sub(r'(src|href)="(style\.css|runtime\.js)', r'\1="/\2', s)
    s = re.sub(r'src="app\.js\?v=[^"]*"', 'src="/app.js?v=%s"' % appv, s)

    def link(m):
        name = m.group(1)
        return 'href="%s%s"' % (pre(lang), '' if name == 'index' else name + '.html')
    s = re.sub(r'href="(index|propiedades|oferty|o-mnie|uslugi|opinie|kontakt|blog)\.html"', link, s)
    # performance: main image first, the rest only when scrolled into view
    def img_attr(m):
        tag = m.group(0)
        if 'ohero-bg' in tag or '{{det.img}}' in tag:
            return tag.replace('<img', '<img fetchpriority="high" decoding="async"', 1)
        if 'loading=' in tag:
            return tag
        return tag.replace('<img', '<img loading="lazy" decoding="async"', 1)
    s = re.sub(r'<img\b[^>]*>', img_attr, s)
    hero = re.search(r'<img[^>]*class="ohero-bg" src="([^"]+)"[^>]*>', s)
    if hero:
        small = hero.group(1).rsplit('.', 1)[0] + '-800.webp'
        has_small = os.path.exists(P(small.lstrip('/')))
        if has_small:
            s = s.replace(hero.group(0), '<picture><source media="(max-width: 700px)" srcset="%s">%s</picture>' % (small, hero.group(0)))
        if page == 'home':
            links = ('<link rel="preload" as="image" href="%s" media="(max-width: 700px)" fetchpriority="high">\n'
                     '<link rel="preload" as="image" href="%s" media="(min-width: 701px)" fetchpriority="high">\n' % (small, hero.group(1))
                     if has_small else '<link rel="preload" as="image" href="%s" fetchpriority="high">\n' % hero.group(1))
            s = s.replace('</head>', links + '</head>', 1)
    boot = '<script>window.__wsLang=%s;window.__wsAlt=%s;window.__wsProps=%s;</script>\n' % (
        json.dumps(lang), json.dumps(alts_path), json.dumps(prop_list))
    s = s.replace('<script src="/runtime.js', boot + '<script src="/runtime.js', 1)
    s = re.sub(r'(<script src="/runtime\.js[^"]*"></script>)', r'\1\n<script src="/ws-nav.js"></script>', s, count=1)
    mount = ('<script>\ndocument.documentElement.lang = %s;\n__dcMount(Component, { page: %s, lang: %s, pid: %d });\n</script>'
             % (json.dumps(lang), json.dumps(page), json.dumps(lang), pid))
    s, n = re.subn(r'<script>\s*\(function \(\) \{\s*var q = new URLSearchParams.*?</script>', lambda m: mount, s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit('mount script not found – update seo.py')
    return s


def page_url(lang, name):
    return NEW + pre(lang) + ('' if name == 'index.html' else name)


def breadcrumb(lang, items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(items)]}


def first_para(htmltext, minlen=80):
    for m in re.finditer(r'<p[^>]*>(.*?)</p>', htmltext, re.S):
        t = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        if len(t) >= minlen:
            return t
    return ''


# ---------------------------------------------------------------- prerender
class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = functools.partial(_Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d' % srv.server_address[1]


def launch(pw):
    for exe in ('/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser'):
        if os.path.exists(exe):
            return pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'], check=True)
    return pw.chromium.launch(args=['--no-sandbox'])


def rd_title(s):
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    return html.unescape(m.group(1)).strip() if m else 'Wiktoria Seipolt'


def collect_blog_posts():
    posts = []
    for l in LANGS:
        d = P('blog', l)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith('.html'):
                continue
            path = os.path.join(d, f)
            s = rd(path)
            art = s[s.find('<article'):] if '<article' in s else s
            h1 = re.search(r'<h1[^>]*>(.*?)</h1>', art, re.S)
            title = html.unescape(re.sub(r'<[^>]+>', '', h1.group(1))).strip() if h1 else rd_title(s)
            img = re.search(r'url\((?:&quot;|["\'])?/?(img/[^)"\'&]+)', art)
            date = None
            lab = re.search(r'·\s*(\d{1,2})\s+([^\s·<]+)\s+(\d{4})\s*·', art)
            if lab:
                mon = lab.group(2).lower().rstrip('.')[:3]
                for ml in [MONTHS[l]] + list(MONTHS.values()):
                    short = [x[:3] for x in ml]
                    if mon in short:
                        date = '%s-%02d-%02d' % (lab.group(3), short.index(mon) + 1, int(lab.group(1)))
                        break
            posts.append({'lang': l, 'file': f, 'path': path, 'url': '/blog/%s/%s' % (l, f), 'title': title,
                          'desc': first_para(art), 'image': absimg(img.group(1) if img else None), 'date': date})
    return posts


RELATED = {'pl': 'Nieruchomości, które mogą Cię zainteresować', 'es': 'Propiedades que te pueden interesar',
           'en': 'Properties you may like'}


def add_related(s, l, text, props_data, purls):
    if 'ws-related' in s or '</article>' not in s:
        return s
    low = re.sub(r'<[^>]+>', ' ', text).lower()
    ids = sorted({k[1] for k in props_data if k[0] == l})
    def score(i):
        loc = props_data[(l, i)]['loc'].lower()
        parts = [x.strip() for x in re.split(r'[,·]', loc) if len(x.strip()) > 3]
        return sum(low.count(x) for x in parts)
    ranked = sorted(ids, key=lambda i: (-score(i), i))[:3]
    cards = []
    for i in ranked:
        d = props_data[(l, i)]
        img = d['img'] or '/img/e8256e051239.jpg'
        if not img.startswith('http') and not img.startswith('/'):
            img = '/' + img
        cards.append('<a href="%s" style="display:block;text-decoration:none;color:inherit;border:1px solid #e4e1d8;background:#fff">'
                     '<img src="%s" alt="%s" loading="lazy" style="width:100%%;aspect-ratio:4/3;object-fit:cover;display:block">'
                     '<span style="display:block;padding:14px 16px"><strong style="display:block;font-size:17px;line-height:1.3">%s</strong>'
                     '<span style="display:block;font-size:13px;opacity:.75;margin-top:4px">%s</span>'
                     '<span style="display:block;font-weight:600;margin-top:6px">%s</span></span></a>'
                     % (purls[l][i], esc(img), esc(d['name']), esc(d['name']), esc(d['loc']), esc(d['price'] or '')))
    block = ('<section class="ws-related" style="max-width:1100px;margin:48px auto 24px;padding:0 20px">'
             '<h2 style="font-size:28px;margin:0 0 18px">%s</h2>'
             '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:18px">%s</div></section>'
             % (RELATED[l], ''.join(cards)))
    return s.replace('</article>', block + '</article>', 1)


def blog_archive(l, posts):
    items = [p for p in posts if p['lang'] == l]
    if not items:
        return ''
    items.sort(key=lambda p: p['date'] or '', reverse=True)
    lis = '\n'.join('<li style="margin:0 0 8px"><a href="%s" style="color:inherit">%s</a></li>' % (p['url'], esc(p['title']))
                    for p in items)
    return ('<section class="wrap ws-archive" style="padding:48px 20px 56px">'
            '<h2 style="font-size:30px;margin:0 0 18px">%s</h2>'
            '<ul style="columns:2 320px;column-gap:40px;margin:0;padding-left:18px;line-height:1.5">%s</ul></section>'
            % (BLOG_ARCH[l], lis))


def main():
    ensure_deps()
    from playwright.sync_api import sync_playwright

    step_old_domain()
    step_webp()
    props, appv = step_appjs()
    purls = prop_urls(props)
    sources = {f: rd(P(f)) for f in list(PAGES) + ['detalle.html']}
    blog_src = rd(P('blog.html')) if os.path.exists(P('blog.html')) else None
    villa_src = rd(P('villa-altamar', 'index.html')) if os.path.exists(P('villa-altamar', 'index.html')) else None

    jobs = []   # (out_path, lang, kind, extra)
    for l in LANGS:
        for f, page in PAGES.items():
            alts = {x: pre(x) + ('' if f == 'index.html' else f) for x in LANGS}
            out = P(l, f) if l != 'pl' else P(f)
            wr(out, dc_page(sources[f], l, page, 0, alts, purls[l], appv))
            jobs.append((out, l, 'dc', {'file': f, 'page': page}))
        for i in range(len(props)):
            alts = {x: purls[x][i] for x in LANGS}
            out = P(purls[l][i].lstrip('/'))
            wr(out, dc_page(sources['detalle.html'], l, 'detail', i, alts, purls[l], appv))
            jobs.append((out, l, 'prop', {'pid': i}))
        if blog_src:
            s = absolutize(blog_src).replace('document.title=T.title', 'void 0')  # keep the SEO title
            s = s.replace('<head>', "<head>\n<script>try{localStorage.setItem('ws_lang',%s)}catch(e){}</script>" % json.dumps(l), 1)
            out = P(l, 'blog.html') if l != 'pl' else P('blog.html')
            wr(out, s)
            jobs.append((out, l, 'blog', {}))
        if villa_src:
            s = absolutize(villa_src, '/villa-altamar/')
            if l == 'pl':
                force = "try{if(!localStorage.getItem('villa-l')&&!localStorage.getItem('ws_lang'))localStorage.setItem('villa-l','pl')}catch(e){}"
            else:
                force = "try{localStorage.setItem('villa-l',%s)}catch(e){}" % json.dumps(l)
            s = s.replace('<head>', '<head>\n<script>%s</script>' % force, 1)
            s = s.replace('href="%s/"' % NEW, 'href="%s%s"' % (NEW, pre(l)))
            out = P('villa-altamar', 'index.html') if l == 'pl' else P(l, 'villa-altamar', 'index.html')
            wr(out, s)
            jobs.append((out, l, 'villa', {}))

    # legacy detalle.html?id=N -> static property page
    legacy = absolutize(sources['detalle.html'])
    legacy = re.sub(r'(src|href)="(style\.css|runtime\.js|app\.js)', r'\1="/\2', legacy)
    redirect = ('<script>(function(){var q=new URLSearchParams(location.search),i=+q.get("id")||0,l=q.get("lang");'
                'if(!/^(pl|es|en)$/.test(l||"")){try{l=localStorage.getItem("ws_lang")}catch(e){}}'
                'if(!/^(pl|es|en)$/.test(l||""))l="pl";var U=%s;location.replace((U[l]||U.pl)[i]||U.pl[0]);})();</script>'
                % json.dumps(purls))
    legacy = legacy.replace('<head>', '<head>\n' + redirect, 1)
    legacy = set_head(legacy, 'pl', 'Wiktoria Seipolt – nieruchomości na Dominikanie', META['pl']['properties'][1],
                      None, None, None, None, robots='noindex, follow')
    wr(P('detalle.html'), legacy)

    # ------------- render
    srv, base = serve()
    rendered = {}
    errors = []
    with sync_playwright() as pw:
        browser = launch(pw)
        ctx = browser.new_context(viewport={'width': 1366, 'height': 900}, locale='pl-PL')

        def block(route):
            if route.request.url.startswith(base):
                return route.continue_()
            return route.abort()
        ctx.route('**/*', block)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        for out, l, kind, extra in jobs:
            rel = '/' + os.path.relpath(out, ROOT).replace(os.sep, '/')
            page.goto(base + rel, wait_until='load')
            if kind in ('dc', 'prop'):
                page.wait_for_function("document.getElementById('dc-root') && document.getElementById('dc-root').children.length > 0")
                page.wait_for_timeout(120)
                data = {'root': page.evaluate("document.getElementById('dc-root').innerHTML")}
                if kind == 'prop':
                    data.update(page.evaluate(
                        "(([pid,l])=>{const c=new Component();c.props={page:'detail',lang:l,pid:pid};c.state={};"
                        "const v=c.renderVals();return {name:v.det.name,loc:v.det.loc,price:v.det.price,desc:v.det.desc,"
                        "gen:v.t.dGeneric,img:v.det.img,specs:v.det.specs,kind:v.det.kind,crumb:v.t.pgProps}})", [extra['pid'], l]))
                elif extra['page'] != 'home':
                    data['crumb'] = page.evaluate(
                        "(([pg,l])=>{const c=new Component();c.props={page:pg,lang:l,pid:0};c.state={};return c.renderVals().pg.title})",
                        [extra['page'], l])
            else:
                page.wait_for_timeout(500)
                data = {'html': page.content()}
            rendered[out] = data
        browser.close()
    srv.shutdown()
    if errors:
        print('JS errors during prerender:', errors[:5])

    # ------------- write final pages
    sitemap = []
    blog_posts = collect_blog_posts()
    for out, l, kind, extra in jobs:
        d = rendered[out]
        if kind in ('dc', 'prop'):
            s = rd(out)
            s = s.replace('<div id="dc-root"></div>', '<div id="dc-root">%s</div>' % d['root'], 1)
            if kind == 'dc':
                f, page = extra['file'], extra['page']
                title, desc = META[l][page]
                url = page_url(l, f)
                alts = {x: page_url(x, f) for x in LANGS}
                graph = [AGENT]
                if page == 'home':
                    graph.append({'@type': 'WebSite', '@id': NEW + '/#website', 'url': NEW + '/',
                                  'name': 'Wiktoria Seipolt – Nieruchomości na Dominikanie', 'inLanguage': l,
                                  'publisher': {'@id': AGENT_ID}})
                else:
                    graph.append(breadcrumb(l, [(HOME_NAME[l], page_url(l, 'index.html')), (d.get('crumb') or title, url)]))
                graph.append({'@type': 'AboutPage' if page == 'about' else 'ContactPage' if page == 'contact' else 'WebPage',
                              'url': url, 'name': title, 'description': desc, 'inLanguage': l, 'about': {'@id': AGENT_ID}})
                s = set_head(s, l, title, desc, url, alts, NEW + '/img/e8256e051239.jpg', graph)
            else:
                i = extra['pid']
                p = props[i]
                price = d['price'] if p.get('pr') else PRICE_ON_REQ[l]
                loc0 = d['loc'].split(',')[0].strip()
                where = d['loc'] if loc0.lower() not in d['name'].lower() else d['loc'].split(',')[-1].strip()
                title = '%s – %s | %s' % (d['name'], where, price) if where.lower() not in d['name'].lower() else '%s | %s' % (d['name'], price)
                if len(title) < 52:
                    title += ' | Wiktoria Seipolt'
                desc_full = (d['desc'] or '').replace(d.get('gen') or '\x00', '').strip()
                desc = clip(desc_full or ('%s, %s: %s. %s. %s' % (d['name'], d['loc'], d['specs'], price, d.get('gen') or '')))
                url = NEW + purls[l][i]
                alts = {x: NEW + purls[x][i] for x in LANGS}
                img = absimg(d['img'])
                listing = {'@type': 'RealEstateListing', 'name': d['name'], 'url': url, 'inLanguage': l,
                           'description': clip(desc_full, 500) or desc, 'image': img,
                           'contentLocation': {'@type': 'Place', 'name': d['loc'],
                                               'address': {'@type': 'PostalAddress', 'addressLocality': d['loc'], 'addressCountry': 'DO'}},
                           'provider': {'@id': AGENT_ID}}
                if p.get('pr'):
                    listing['offers'] = {'@type': 'Offer', 'price': p['pr'], 'priceCurrency': 'USD',
                                         'availability': 'https://schema.org/InStock', 'seller': {'@id': AGENT_ID}}
                graph = [AGENT, listing, breadcrumb(l, [(HOME_NAME[l], page_url(l, 'index.html')),
                                                        (d.get('crumb') or 'Properties', page_url(l, 'propiedades.html')),
                                                        (d['name'], url)])]
                s = set_head(s, l, title, desc, url, alts, img, graph)
            wr(out, s)
            sitemap.append(NEW + ('/' + os.path.relpath(out, ROOT).replace(os.sep, '/')).replace('/index.html', '/'))
        elif kind == 'blog':
            s = d['html']
            arch = blog_archive(l, blog_posts)
            s = re.sub(r'(<footer)', lambda m: arch + '\n' + m.group(1), s, count=1) if '<footer' in s else s.replace('</body>', arch + '</body>', 1)
            title, desc = META[l]['blog']
            url = NEW + pre(l) + 'blog.html'
            alts = {x: NEW + pre(x) + 'blog.html' for x in LANGS}
            graph = [AGENT, {'@type': 'Blog', 'url': url, 'name': title, 'description': desc, 'inLanguage': l,
                             'publisher': {'@id': AGENT_ID}},
                     breadcrumb(l, [(HOME_NAME[l], page_url(l, 'index.html')), ('Blog', url)])]
            s = set_head(s, l, title, desc, url, alts, NEW + '/img/e8256e051239.jpg', graph)
            wr(out, s)
            sitemap.append(url)
        elif kind == 'villa':
            s = d['html']
            title, desc = META[l]['villa']
            url = NEW + pre(l) + 'villa-altamar/'
            alts = {x: NEW + pre(x) + 'villa-altamar/' for x in LANGS}
            img = NEW + '/villa-altamar/img/compartir.jpg'
            graph = [AGENT, {'@type': 'RealEstateListing', 'name': 'Villa Altamar', 'url': url, 'inLanguage': l,
                             'description': desc, 'image': img,
                             'offers': {'@type': 'Offer', 'price': 1999999, 'priceCurrency': 'USD', 'seller': {'@id': AGENT_ID}},
                             'contentLocation': {'@type': 'Place', 'name': 'Cap Cana',
                                                 'address': {'@type': 'PostalAddress', 'addressLocality': 'Cap Cana, Punta Cana', 'addressCountry': 'DO'}},
                             'provider': {'@id': AGENT_ID}}]
            s = set_head(s, l, title, desc, url, alts, img, graph)
            wr(out, s)
            sitemap.append(url)

    props_data = {(o[1], o[3]['pid']): rendered[o[0]] for o in jobs if o[2] == 'prop'}

    # blog posts: own description, BlogPosting, x-default, related properties
    for post in blog_posts:
        s = rd(post['path'])
        l = post['lang']
        url = NEW + post['url']
        alts = {x: NEW + '/blog/%s/%s' % (x, post['file']) for x in LANGS if os.path.exists(P('blog', x, post['file']))}
        desc = clip(post['desc']) or META[l]['blog'][1]
        art = {'@type': 'BlogPosting', 'headline': post['title'][:110], 'url': url, 'mainEntityOfPage': url,
               'description': desc, 'inLanguage': l, 'image': post['image'],
               'author': {'@type': 'Person', 'name': 'Wiktoria Seipolt', 'url': page_url(l, 'o-mnie.html')},
               'publisher': {'@id': AGENT_ID}}
        if post['date']:
            art['datePublished'] = post['date']
        graph = [AGENT, art, breadcrumb(l, [(HOME_NAME[l], page_url(l, 'index.html')), ('Blog', NEW + pre(l) + 'blog.html'),
                                            (post['title'], url)])]
        s = set_head(s, l, rd_title(s), desc, url, alts, post['image'], graph, og_type='article')
        s = add_related(s, l, rd(post['path']), props_data, purls)
        wr(post['path'], s)
        sitemap.append(url)

    # clean ?lang= links everywhere
    def lang_link(m):
        name, l = m.group(2), m.group(3)
        return 'href="%s%s%s"' % (pre(l), '' if name == 'index' else name + '.html', m.group(4) or '')
    for f in all_html():
        s = rd(f)
        n = re.sub(r'href="(/?)(index|propiedades|oferty|o-mnie|uslugi|opinie|kontakt|blog)\.html\?lang=(pl|es|en)(#[^"]*)?"', lang_link, s)
        if n != s:
            wr(f, n)

    # sitemap + robots + 404
    today = datetime.date.today().isoformat()
    sitemap = sorted(set(sitemap))
    with open(P('sitemap.xml'), 'w', encoding='utf-8') as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in sitemap:
            fh.write('  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (u, today))
        fh.write('</urlset>\n')
    bots = ['Googlebot', 'Google-Extended', 'Bingbot', 'GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot',
            'Claude-SearchBot', 'Claude-User', 'anthropic-ai', 'PerplexityBot', 'Perplexity-User', 'Applebot',
            'Applebot-Extended', 'CCBot', 'meta-externalagent', 'DuckAssistBot', 'YandexBot']
    robots = ''.join('User-agent: %s\nAllow: /\n\n' % b for b in bots)
    robots += 'User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % NEW
    wr(P('robots.txt'), robots)
    wr(P('llms.txt'), LLMS.replace('{NEW}', NEW))
    s404 = P('404.html')
    if os.path.exists(s404) and 'name="robots"' not in rd(s404):
        wr(s404, rd(s404).replace('<head>', '<head><meta name="robots" content="noindex">', 1))
    # floating contact button on every page (widget.js)
    if os.path.exists(P('widget.js')):
        tag = '<script defer src="/widget.js?v=%s"></script>' % hashlib.md5(rd(P('widget.js')).encode()).hexdigest()[:8]
        for f in all_html():
            s = rd(f)
            if '</body>' in s and '/widget.js' not in s:
                i = s.rindex('</body>')
                wr(f, s[:i] + tag + '\n' + s[i:])

    print('SEO ok: %d URLs in sitemap, %d properties x %d languages' % (len(sitemap), len(props), len(LANGS)))


if __name__ == '__main__':
    main()
