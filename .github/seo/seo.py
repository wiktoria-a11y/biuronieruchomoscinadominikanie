"""SEO: posicionamiento en dom-inikana-nieruchomosci.com.
Se ejecuta al publicar (en ambos dominios). No modifica el repo, solo la copia publicada.
- canonical + og:url de cada pagina -> dominio nuevo
- cualquier https://biuronieruchomoscinadominikanie.com en los .html -> dominio nuevo
- genera sitemap.xml y robots.txt con el dominio nuevo
"""
import datetime, os, re, sys

NEW = 'https://dom-inikana-nieruchomosci.com'
OLD = re.compile(r'https?://(?:www\.)?biuronieruchomoscinadominikanie\.com')
root = sys.argv[1] if len(sys.argv) > 1 else '.'
urls = []

for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if not d.startswith('.')]
    for f in fn:
        if not f.endswith('.html'):
            continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        s = open(p, encoding='utf-8').read()
        s = OLD.sub(NEW, s)
        if rel == 'detalle.html':
            # una sola URL para todas las fichas (?id=N): sin canonical fijo,
            # si no Google uniria todas las propiedades en una sola pagina
            pass
        elif rel == '404.html':
            if 'name="robots"' not in s:
                s = s.replace('</head>', '<meta name="robots" content="noindex">\n</head>', 1)
        else:
            path = rel[:-len('index.html')] if rel.endswith('index.html') else rel
            url = NEW + '/' + path
            s = re.sub(r'<link[^>]*rel=["\']canonical["\'][^>]*>\s*', '', s, flags=re.I)
            tag = '<link rel="canonical" href="%s">' % url
            og = re.compile(r'(<meta[^>]*property=["\']og:url["\'][^>]*content=["\'])[^"\']*', re.I)
            if og.search(s):
                s = og.sub(lambda m: m.group(1) + url, s)
            elif 'og:url' not in s:
                tag += '\n<meta property="og:url" content="%s">' % url
            s = s.replace('</head>', tag + '\n</head>', 1)
            urls.append(url)
        open(p, 'w', encoding='utf-8').write(s)

today = datetime.date.today().isoformat()
with open(os.path.join(root, 'sitemap.xml'), 'w', encoding='utf-8') as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for u in sorted(urls):
        fh.write('  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n' % (u, today))
    fh.write('</urlset>\n')
with open(os.path.join(root, 'robots.txt'), 'w', encoding='utf-8') as fh:
    fh.write('User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n' % NEW)
print('SEO ok:', len(urls), 'paginas')
