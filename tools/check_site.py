"""Check rendered HTML independent of the generator's link registry."""
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from publish_site import OUT, BASE, substantive
from gnal import check


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.canonical = []
        self.description = ''
        self.noindex = False
        self.headers = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href', '').startswith(BASE):
            self.links.add(a['href'])
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical.append(a['href'])
        if tag == 'meta' and a.get('name') == 'description':
            self.description = a['content']
        if tag == 'meta' and a.get('name') == 'robots':
            self.noindex = 'noindex' in a['content']
        if tag == 'h1':
            self.headers += 1


def verify():
    claim = dict(kind='claim', id='sample', status='tentative')
    check(not substantive(claim), 'Unclassified tentative claim')
    check(substantive(dict(claim, publication='article')), 'Article omitted')
    check(not substantive(dict(claim, publication='journal', status='confirmed')), 'Journal indexed')
    check(not substantive(dict(claim, publication='article', replacedBy='new')), 'Old revision indexed')
    urls = ET.parse(OUT / 'sitemap.xml').findall('{*}url/{*}loc')
    listed = {x.text for x in urls}
    check(len(listed) == len(urls) <= 50000 and BASE in listed, 'Invalid sitemap')
    seen, pending, eligible = set(), [BASE], set()
    while pending:
        url = pending.pop()
        if url in seen:
            continue
        seen.add(url)
        rel = url.removeprefix(BASE)
        parser = Audit()
        parser.feed((OUT / rel / 'index.html').read_text(encoding='utf8'))
        parser.close()
        check(parser.canonical == [url] and parser.description and parser.headers == 1, url)
        if not parser.noindex:
            check(not rel.startswith('journal/'), url)
            eligible.add(url)
        pending.extend(parser.links - seen)
    check(eligible == listed, 'Sitemap disagrees with robots metadata')
    check(len(seen) == len(list(OUT.rglob('*.html'))), 'Orphan HTML')
    print(f'Validated {len(seen)} reachable pages and {len(listed)} canonical sitemap URLs')


if __name__ == '__main__':
    verify()
